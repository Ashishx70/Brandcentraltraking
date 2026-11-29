import calendar
import json
import threading
from datetime import date, datetime
from typing import List, Optional, Tuple
from zoneinfo import ZoneInfo

import psycopg2
from psycopg2 import OperationalError, InterfaceError
from psycopg2.extras import execute_values
from psycopg2.pool import ThreadedConnectionPool

import config

IST_TZ = ZoneInfo("Asia/Kolkata")


def get_ist_now() -> datetime:
    return datetime.now(IST_TZ)


def get_ist_today() -> date:
    return get_ist_now().date()


def compute_monthly_cutoff(today_ist: Optional[date] = None) -> date:
    """
    Exact calendar-month retention cutoff:
    - Normal day (e.g. Feb 1): deletes sync_date <= Jan 1 (same day last month).
    - Month-end (e.g. Feb 28 or Apr 30): deletes sync_date <= end of previous month
      (so Feb 28 deletes Jan 28..31; Apr 30 deletes Mar 30..31).
    """
    d = today_ist or get_ist_today()
    prev_year = d.year - 1 if d.month == 1 else d.year
    prev_month = 12 if d.month == 1 else d.month - 1

    last_day_curr = calendar.monthrange(d.year, d.month)[1]
    last_day_prev = calendar.monthrange(prev_year, prev_month)[1]

    if d.day == last_day_curr:
        cutoff_day = last_day_prev
    else:
        cutoff_day = min(d.day, last_day_prev)
    return date(prev_year, prev_month, cutoff_day)


def _compact_events_json(events) -> str:
    if not events:
        return "[]"
    try:
        if isinstance(events, str):
            parsed = json.loads(events)
        else:
            parsed = list(events)
        return json.dumps(parsed[:25], separators=(",", ":"), ensure_ascii=False)
    except Exception:
        return "[]"


class TiDBService:
    _pool_lock = threading.Lock()
    _pool: Optional[ThreadedConnectionPool] = None
    _schema_ready = False

    @classmethod
    def is_configured(cls) -> bool:
        return bool(getattr(config, "TIDB_DATABASE_URL", ""))

    @classmethod
    def _reset_pool(cls):
        with cls._pool_lock:
            if cls._pool is not None:
                try:
                    cls._pool.closeall()
                except Exception:
                    pass
                cls._pool = None

    @classmethod
    def _get_pool(cls) -> ThreadedConnectionPool:
        with cls._pool_lock:
            if cls._pool is None:
                cls._pool = ThreadedConnectionPool(
                    minconn=1,
                    maxconn=4,
                    dsn=config.TIDB_DATABASE_URL,
                    connect_timeout=15,
                )
            return cls._pool

    @classmethod
    def _run(cls, fn):
        """Execute DB callback with automatic reconnect retry on stale TLS connections."""
        if not cls.is_configured():
            return None

        last_err = None
        for attempt in range(2):
            pool = cls._get_pool()
            conn = None
            bad_conn = False
            try:
                conn = pool.getconn()
                conn.autocommit = False
                res = fn(conn)
                conn.commit()
                return res
            except (OperationalError, InterfaceError) as err:
                last_err = err
                bad_conn = True
                if conn:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                cls._reset_pool()
                if attempt == 0:
                    continue
                raise
            except Exception:
                if conn:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                raise
            finally:
                if conn is not None and not bad_conn:
                    try:
                        pool.putconn(conn)
                    except Exception:
                        pass
        raise last_err

    @classmethod
    def init_schema(cls):
        if not cls.is_configured() or cls._schema_ready:
            return

        def _init(conn):
            with conn.cursor() as cur:
                cur.execute("""
                CREATE TABLE IF NOT EXISTS tidb_shipments (
                    id BIGSERIAL PRIMARY KEY,
                    sync_date DATE NOT NULL,
                    batch_id VARCHAR(64) NOT NULL,
                    batch_seq INTEGER NOT NULL DEFAULT 1,
                    row_order INTEGER NOT NULL DEFAULT 0,
                    module VARCHAR(32) NOT NULL DEFAULT 'sale',
                    channel TEXT DEFAULT '',
                    seller_name TEXT DEFAULT '',
                    return_date TEXT DEFAULT '',
                    return_id TEXT DEFAULT '',
                    mp_date TEXT DEFAULT '',
                    days_left TEXT DEFAULT '',
                    invoice_no TEXT DEFAULT '',
                    order_id TEXT DEFAULT '',
                    item_sku TEXT DEFAULT '',
                    amt TEXT DEFAULT '',
                    tracking_number VARCHAR(128) NOT NULL,
                    courier TEXT DEFAULT '',
                    platform_status TEXT DEFAULT '',
                    status TEXT DEFAULT 'Pending',
                    last_location TEXT DEFAULT 'Awaiting scan',
                    timestamp_val TEXT DEFAULT '-',
                    last_sync TEXT DEFAULT '-',
                    screenshot TEXT DEFAULT '-',
                    events_json TEXT DEFAULT '[]',
                    created_at TIMESTAMPTZ DEFAULT NOW(),
                    updated_at TIMESTAMPTZ DEFAULT NOW(),
                    UNIQUE (sync_date, module, batch_id, row_order)
                );
                """)
                cur.execute("CREATE INDEX IF NOT EXISTS idx_tidb_ship_date_mod ON tidb_shipments (sync_date, module, batch_seq, row_order);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_tidb_ship_awb ON tidb_shipments (tracking_number);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_tidb_ship_batch ON tidb_shipments (batch_id);")

        cls._run(_init)
        cls._schema_ready = True

    @classmethod
    def upsert_batch_initial(cls, batch_id: str, module: str, shipments: List[dict], sync_date_str: Optional[str] = None) -> str:
        """
        Save or rewrite a batch in TiDB for sync_date (defaults to today IST).
        - Same batch_id re-sync rewrites existing rows in place.
        - New batch_id on same day gets next batch_seq and appends below previous batches.
        """
        if not cls.is_configured() or not shipments:
            return sync_date_str or get_ist_today().isoformat()

        cls.init_schema()
        mod_norm = (module or "sale").strip().lower()
        target_date = sync_date_str or get_ist_today().isoformat()

        def _op(conn):
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT sync_date, batch_seq FROM tidb_shipments WHERE batch_id = %s LIMIT 1;",
                    (batch_id,),
                )
                existing = cur.fetchone()
                if existing:
                    eff_date = existing[0].isoformat() if hasattr(existing[0], "isoformat") else str(existing[0])
                    batch_seq = int(existing[1] or 1)
                else:
                    eff_date = target_date
                    cur.execute(
                        "SELECT COALESCE(MAX(batch_seq), 0) + 1 FROM tidb_shipments WHERE sync_date = %s AND module = %s;",
                        (eff_date, mod_norm),
                    )
                    batch_seq = int(cur.fetchone()[0] or 1)

                rows = []
                for idx, s in enumerate(shipments):
                    rows.append((
                        eff_date,
                        batch_id,
                        batch_seq,
                        idx,
                        mod_norm,
                        s.get("channel", "") or "",
                        s.get("seller_name", "") or "",
                        s.get("return_date", "") or "",
                        s.get("return_id", "") or "",
                        s.get("mp_date", "") or "",
                        s.get("days_left", "") or "",
                        s.get("invoice_no", "") or "",
                        s.get("order_id", "") or "",
                        s.get("item_sku", "") or "",
                        s.get("amt", "") or "",
                        str(s.get("tracking_number", "")).strip(),
                        s.get("courier", "") or "",
                        s.get("platform_status", "") or "",
                        s.get("status", "Pending") or "Pending",
                        s.get("last_location", "Awaiting scan") or "Awaiting scan",
                        s.get("timestamp", "-") or "-",
                        s.get("last_sync", "-") or "-",
                        s.get("screenshot", "-") or "-",
                        _compact_events_json(s.get("events", [])),
                    ))

                sql = """
                INSERT INTO tidb_shipments (
                    sync_date, batch_id, batch_seq, row_order, module,
                    channel, seller_name, return_date, return_id, mp_date,
                    days_left, invoice_no, order_id, item_sku, amt,
                    tracking_number, courier, platform_status, status,
                    last_location, timestamp_val, last_sync, screenshot, events_json
                ) VALUES %s
                ON CONFLICT (sync_date, module, batch_id, row_order)
                DO UPDATE SET
                    courier = EXCLUDED.courier,
                    status = EXCLUDED.status,
                    last_location = EXCLUDED.last_location,
                    timestamp_val = EXCLUDED.timestamp_val,
                    last_sync = EXCLUDED.last_sync,
                    screenshot = EXCLUDED.screenshot,
                    events_json = EXCLUDED.events_json,
                    updated_at = NOW();
                """
                # Chunk into 1000-row bursts to stay well within packet/memory budgets
                for i in range(0, len(rows), 1000):
                    execute_values(cur, sql, rows[i:i + 1000], page_size=500)
                return eff_date

        return cls._run(_op)

    @classmethod
    def update_shipments_batch(cls, default_batch_id: str, items: List[dict]):
        """Bulk-update tracked status fields for completed items without duplicating rows."""
        if not cls.is_configured() or not items:
            return

        cls.init_schema()

        def _op(conn):
            # Deduplicate within this update slice by (batch_id, tracking_number)
            unique_map = {}
            for s in items:
                awb = str(s.get("tracking_number", "")).strip()
                if not awb:
                    continue
                bid = str(s.get("batch_id") or default_batch_id or "").strip()
                if not bid:
                    continue
                unique_map[(bid, awb)] = (
                    bid,
                    awb,
                    s.get("courier", "") or "",
                    s.get("status", "Pending") or "Pending",
                    s.get("last_location", "Awaiting scan") or "Awaiting scan",
                    s.get("timestamp", "-") or "-",
                    s.get("last_sync", "-") or "-",
                    s.get("screenshot", "-") or "-",
                    _compact_events_json(s.get("events", [])),
                )
            if not unique_map:
                return
            vals = list(unique_map.values())
            sql = """
            UPDATE tidb_shipments AS t
            SET
                courier = COALESCE(NULLIF(v.courier, ''), t.courier),
                status = v.status,
                last_location = v.last_location,
                timestamp_val = v.timestamp_val,
                last_sync = v.last_sync,
                screenshot = CASE WHEN v.screenshot <> '-' THEN v.screenshot ELSE t.screenshot END,
                events_json = CASE WHEN v.events_json <> '[]' THEN v.events_json ELSE t.events_json END,
                updated_at = NOW()
            FROM (VALUES %s) AS v(batch_id, tracking_number, courier, status, last_location, timestamp_val, last_sync, screenshot, events_json)
            WHERE t.batch_id = v.batch_id AND t.tracking_number = v.tracking_number;
            """
            with conn.cursor() as cur:
                execute_values(cur, sql, vals, page_size=200)

        cls._run(_op)

    @classmethod
    def get_available_dates(cls, module: str = "all") -> dict:
        today_str = get_ist_today().isoformat()
        if not cls.is_configured():
            return {"today": today_str, "default_date": today_str, "dates": []}

        cls.init_schema()
        mod_norm = (module or "all").strip().lower()

        def _op(conn):
            with conn.cursor() as cur:
                if mod_norm in ("sale", "return"):
                    cur.execute(
                        "SELECT sync_date, COUNT(*) FROM tidb_shipments WHERE module = %s GROUP BY sync_date ORDER BY sync_date DESC;",
                        (mod_norm,),
                    )
                else:
                    cur.execute(
                        "SELECT sync_date, COUNT(*) FROM tidb_shipments GROUP BY sync_date ORDER BY sync_date DESC;"
                    )
                date_rows = cur.fetchall()

            dates_list = [
                {"date": r[0].isoformat() if hasattr(r[0], "isoformat") else str(r[0]), "count": int(r[1])}
                for r in date_rows
            ]
            date_set = {d["date"] for d in dates_list}
            if today_str in date_set:
                default_date = today_str
            elif dates_list:
                default_date = dates_list[0]["date"]
            else:
                default_date = today_str

            return {"today": today_str, "default_date": default_date, "dates": dates_list}

        return cls._run(_op)

    @classmethod
    def load_shipments_by_date_range(
        cls,
        start_date: str,
        end_date: str,
        module: str = "all",
        offset: int = 0,
        limit: int = 15000,
    ) -> dict:
        """
        Load shipments for a single date or From-To range.
        Excludes heavy events_json to protect Render 512MB RAM and keep transfers fast.
        """
        if not cls.is_configured():
            return {"shipments": [], "stats": {"total": 0, "delivered": 0, "transit": 0, "failed": 0}, "total_count": 0, "has_more": False}

        cls.init_schema()
        mod_norm = (module or "all").strip().lower()
        s_date = start_date
        e_date = end_date or start_date
        if s_date > e_date:
            s_date, e_date = e_date, s_date

        safe_limit = max(1, min(int(limit or 15000), 15000))
        safe_offset = max(0, int(offset or 0))

        def _op(conn):
            with conn.cursor() as cur:
                where_sql = "sync_date BETWEEN %s AND %s"
                params: list = [s_date, e_date]
                if mod_norm in ("sale", "return"):
                    where_sql += " AND module = %s"
                    params.append(mod_norm)

                cur.execute(f"""
                SELECT
                    COUNT(*),
                    COALESCE(SUM(CASE WHEN LOWER(status) = 'delivered' THEN 1 ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN LOWER(status) LIKE '%%transit%%' OR LOWER(status) LIKE '%%picked%%' OR LOWER(status) LIKE '%%out for%%' THEN 1 ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN LOWER(status) LIKE '%%fail%%' OR LOWER(status) LIKE '%%invalid%%' OR LOWER(status) LIKE '%%error%%' OR LOWER(status) LIKE '%%return%%' OR LOWER(status) LIKE '%%cancel%%' OR LOWER(status) LIKE '%%except%%' THEN 1 ELSE 0 END), 0)
                FROM tidb_shipments
                WHERE {where_sql};
                """, params)
                st_row = cur.fetchone()
                total_count = int(st_row[0] or 0)
                stats = {
                    "total": total_count,
                    "delivered": int(st_row[1] or 0),
                    "transit": int(st_row[2] or 0),
                    "failed": int(st_row[3] or 0),
                }

                cur.execute(f"""
                SELECT
                    id, sync_date, batch_id, batch_seq, module,
                    channel, seller_name, return_date, return_id, mp_date,
                    days_left, invoice_no, order_id, item_sku, amt,
                    tracking_number, courier, platform_status, status,
                    last_location, timestamp_val, last_sync, screenshot
                FROM tidb_shipments
                WHERE {where_sql}
                ORDER BY sync_date DESC, batch_seq ASC, row_order ASC, id ASC
                LIMIT %s OFFSET %s;
                """, params + [safe_limit, safe_offset])

                rows = cur.fetchall()
                shipments = []
                for r in rows:
                    shipments.append({
                        "db_id": r[0],
                        "sync_date": r[1].isoformat() if hasattr(r[1], "isoformat") else str(r[1]),
                        "batch_id": r[2],
                        "batch_seq": r[3],
                        "module": r[4],
                        "channel": r[5] or "",
                        "seller_name": r[6] or "",
                        "return_date": r[7] or "",
                        "return_id": r[8] or "",
                        "mp_date": r[9] or "",
                        "days_left": r[10] or "",
                        "invoice_no": r[11] or "",
                        "order_id": r[12] or "",
                        "item_sku": r[13] or "",
                        "amt": r[14] or "",
                        "tracking_number": r[15],
                        "courier": r[16] or "",
                        "platform_status": r[17] or "",
                        "status": r[18] or "Pending",
                        "last_location": r[19] or "Awaiting scan",
                        "timestamp": r[20] or "-",
                        "last_sync": r[21] or "-",
                        "screenshot": r[22] or "-",
                    })

                return {
                    "shipments": shipments,
                    "stats": stats,
                    "total_count": total_count,
                    "has_more": (safe_offset + len(shipments)) < total_count,
                }

        return cls._run(_op)

    @classmethod
    def search_awb_history(cls, query: str, module: str = "all", limit: int = 200) -> List[dict]:
        """Cross-date universal AWB search returning every sync occurrence across all stored dates."""
        if not cls.is_configured():
            return []
        q = (query or "").strip()
        if not q:
            return []

        cls.init_schema()
        mod_norm = (module or "all").strip().lower()
        safe_limit = max(1, min(int(limit or 200), 500))

        def _op(conn):
            with conn.cursor() as cur:
                like_q = f"%{q.upper()}%"
                where_sql = "UPPER(tracking_number) LIKE %s"
                params: list = [like_q]
                if mod_norm in ("sale", "return"):
                    where_sql += " AND module = %s"
                    params.append(mod_norm)

                cur.execute(f"""
                SELECT
                    id, sync_date, batch_id, batch_seq, module,
                    channel, seller_name, return_date, return_id, mp_date,
                    days_left, invoice_no, order_id, item_sku, amt,
                    tracking_number, courier, platform_status, status,
                    last_location, timestamp_val, last_sync, screenshot
                FROM tidb_shipments
                WHERE {where_sql}
                ORDER BY sync_date DESC, updated_at DESC, id DESC
                LIMIT %s;
                """, params + [safe_limit])

                out = []
                for r in cur.fetchall():
                    out.append({
                        "db_id": r[0],
                        "sync_date": r[1].isoformat() if hasattr(r[1], "isoformat") else str(r[1]),
                        "batch_id": r[2],
                        "batch_seq": r[3],
                        "module": r[4],
                        "channel": r[5] or "",
                        "seller_name": r[6] or "",
                        "return_date": r[7] or "",
                        "return_id": r[8] or "",
                        "mp_date": r[9] or "",
                        "days_left": r[10] or "",
                        "invoice_no": r[11] or "",
                        "order_id": r[12] or "",
                        "item_sku": r[13] or "",
                        "amt": r[14] or "",
                        "tracking_number": r[15],
                        "courier": r[16] or "",
                        "platform_status": r[17] or "",
                        "status": r[18] or "Pending",
                        "last_location": r[19] or "Awaiting scan",
                        "timestamp": r[20] or "-",
                        "last_sync": r[21] or "-",
                        "screenshot": r[22] or "-",
                    })
                return out

        return cls._run(_op)

    @classmethod
    def get_row_events(cls, db_id: Optional[int] = None, awb: Optional[str] = None) -> Optional[dict]:
        """Fetch timeline events on demand for either a specific historical row ID or latest AWB."""
        if not cls.is_configured():
            return None
        cls.init_schema()

        def _op(conn):
            with conn.cursor() as cur:
                if db_id is not None:
                    cur.execute(
                        "SELECT tracking_number, courier, status, last_location, timestamp_val, screenshot, events_json FROM tidb_shipments WHERE id = %s LIMIT 1;",
                        (int(db_id),),
                    )
                elif awb:
                    cur.execute(
                        "SELECT tracking_number, courier, status, last_location, timestamp_val, screenshot, events_json FROM tidb_shipments WHERE tracking_number = %s ORDER BY sync_date DESC, updated_at DESC, id DESC LIMIT 1;",
                        (awb.strip(),),
                    )
                else:
                    return None
                r = cur.fetchone()
                if not r:
                    return None
                try:
                    ev = json.loads(r[6] or "[]")
                except Exception:
                    ev = []
                return {
                    "tracking_number": r[0],
                    "courier": r[1] or "",
                    "status": r[2] or "Pending",
                    "last_location": r[3] or "",
                    "timestamp": r[4] or "-",
                    "screenshot": r[5] or "-",
                    "events": ev,
                }

        return cls._run(_op)

    @classmethod
    def cleanup_expired_data(cls, today_ist: Optional[date] = None) -> dict:
        """Delete rows older than or equal to the exact calendar-month cutoff."""
        ref_date = today_ist or get_ist_today()
        cutoff = compute_monthly_cutoff(ref_date)
        if not cls.is_configured():
            return {"run_date_ist": ref_date.isoformat(), "cutoff_date": cutoff.isoformat(), "deleted_rows": 0}

        cls.init_schema()

        def _op(conn):
            with conn.cursor() as cur:
                cur.execute("DELETE FROM tidb_shipments WHERE sync_date <= %s;", (cutoff.isoformat(),))
                return cur.rowcount

        deleted = cls._run(_op)
        return {
            "run_date_ist": ref_date.isoformat(),
            "cutoff_date": cutoff.isoformat(),
            "deleted_rows": int(deleted or 0),
        }
