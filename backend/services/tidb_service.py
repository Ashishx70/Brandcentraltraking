import calendar
import json
import math
import threading
import time
from datetime import date, datetime
from typing import List, Optional, Tuple
from zoneinfo import ZoneInfo

import psycopg2
from psycopg2 import OperationalError, InterfaceError
from psycopg2.extras import execute_values
from psycopg2.pool import ThreadedConnectionPool
import requests
from requests.auth import HTTPDigestAuth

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
    _cloud_api_lock = threading.Lock()
    _cloud_api_cache: dict = {"ts": 0.0, "data": None}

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
                cur.execute("""
                CREATE TABLE IF NOT EXISTS tidb_monthly_usage (
                    usage_month VARCHAR(7) PRIMARY KEY,
                    rows_written BIGINT NOT NULL DEFAULT 0,
                    rows_read BIGINT NOT NULL DEFAULT 0,
                    rows_deleted BIGINT NOT NULL DEFAULT 0,
                    db_requests BIGINT NOT NULL DEFAULT 0,
                    bytes_written BIGINT NOT NULL DEFAULT 0,
                    updated_at TIMESTAMPTZ DEFAULT NOW()
                );
                """)

        cls._run(_init)
        cls._schema_ready = True

    @staticmethod
    def _record_usage(cur, rows_written: int = 0, rows_read: int = 0, rows_deleted: int = 0, db_requests: int = 1, bytes_written: int = 0):
        month_key = get_ist_today().strftime("%Y-%m")
        cur.execute("""
        INSERT INTO tidb_monthly_usage (
            usage_month, rows_written, rows_read, rows_deleted, db_requests, bytes_written, updated_at
        ) VALUES (%s, %s, %s, %s, %s, %s, NOW())
        ON CONFLICT (usage_month) DO UPDATE SET
            rows_written = tidb_monthly_usage.rows_written + EXCLUDED.rows_written,
            rows_read = tidb_monthly_usage.rows_read + EXCLUDED.rows_read,
            rows_deleted = tidb_monthly_usage.rows_deleted + EXCLUDED.rows_deleted,
            db_requests = tidb_monthly_usage.db_requests + EXCLUDED.db_requests,
            bytes_written = tidb_monthly_usage.bytes_written + EXCLUDED.bytes_written,
            updated_at = NOW();
        """, (month_key, int(rows_written), int(rows_read), int(rows_deleted), int(db_requests), int(bytes_written)))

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
                approx_bytes = sum(sum(len(str(c)) for c in r) + 180 for r in rows)
                cls._record_usage(cur, rows_written=len(rows), db_requests=max(1, (len(rows) + 999) // 1000), bytes_written=approx_bytes)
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
                updated_cnt = int(cur.rowcount or 0)
                if updated_cnt > 0:
                    approx_bytes = sum(sum(len(str(c)) for c in v) + 90 for v in vals)
                    cls._record_usage(cur, rows_written=len(vals), db_requests=1, bytes_written=approx_bytes)
                return updated_cnt

        return cls._run(_op) or 0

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
    def _build_history_filter_clause(
        cls,
        s_date: str,
        e_date: str,
        mod_norm: str,
        search: Optional[str] = None,
        courier: Optional[str] = None,
        status: Optional[str] = None,
    ) -> Tuple[str, list]:
        """Build SQL WHERE condition and parameters for TiDB history queries."""
        where_sql = "sync_date BETWEEN %s AND %s"
        params: list = [s_date, e_date]
        if mod_norm in ("sale", "return"):
            where_sql += " AND module = %s"
            params.append(mod_norm)

        search_term = (search or "").strip()
        if search_term:
            search_pattern = f"%{search_term}%"
            where_sql += """ AND (
                tracking_number ILIKE %s OR
                order_id ILIKE %s OR
                return_id ILIKE %s OR
                invoice_no ILIKE %s OR
                item_sku ILIKE %s OR
                seller_name ILIKE %s OR
                courier ILIKE %s OR
                channel ILIKE %s OR
                amt ILIKE %s OR
                last_location ILIKE %s
            )"""
            params.extend([search_pattern] * 10)

        if courier and courier.strip().lower() != "all":
            where_sql += " AND LOWER(courier) = %s"
            params.append(courier.strip().lower())

        if status and status.strip().lower() != "all":
            st = status.strip().lower()
            if st == "delivered":
                where_sql += " AND LOWER(status) = 'delivered'"
            elif st in ("in transit", "transit"):
                where_sql += " AND (LOWER(status) LIKE '%%transit%%' OR LOWER(status) LIKE '%%picked%%' OR LOWER(status) LIKE '%%out for%%')"
            elif st in ("exception", "exceptions", "failed"):
                where_sql += " AND (LOWER(status) LIKE '%%fail%%' OR LOWER(status) LIKE '%%invalid%%' OR LOWER(status) LIKE '%%error%%' OR LOWER(status) LIKE '%%return%%' OR LOWER(status) LIKE '%%cancel%%' OR LOWER(status) LIKE '%%except%%')"
            elif st == "pending":
                where_sql += " AND (status IS NULL OR LOWER(status) = 'pending' OR status = '' OR status = '-')"

        return where_sql, params

    @classmethod
    def load_shipments_by_date_range(
        cls,
        start_date: str,
        end_date: str,
        module: str = "all",
        offset: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
        courier: Optional[str] = None,
        status: Optional[str] = None,
    ) -> dict:
        """
        Load shipments for a single date or From-To range with server-side pagination & search.
        Excludes heavy events_json to protect Render 512MB RAM and keep transfers fast.
        """
        if not cls.is_configured():
            return {
                "shipments": [],
                "stats": {"total": 0, "delivered": 0, "transit": 0, "failed": 0},
                "total_count": 0,
                "filtered_count": 0,
                "page": 1,
                "limit": limit or 50,
                "total_pages": 1,
                "has_more": False,
            }

        cls.init_schema()
        mod_norm = (module or "all").strip().lower()
        s_date = start_date
        e_date = end_date or start_date
        if s_date > e_date:
            s_date, e_date = e_date, s_date

        safe_limit = max(1, min(int(limit or 50), 1000))
        safe_offset = max(0, int(offset or 0))

        # Base date range condition (for overall date stats)
        base_where_sql = "sync_date BETWEEN %s AND %s"
        base_params: list = [s_date, e_date]
        if mod_norm in ("sale", "return"):
            base_where_sql += " AND module = %s"
            base_params.append(mod_norm)

        # Filtered condition (for search/courier/status)
        filter_where_sql, filter_params = cls._build_history_filter_clause(
            s_date, e_date, mod_norm, search, courier, status
        )
        has_filter = bool(
            (search and search.strip())
            or (courier and courier.strip().lower() != "all")
            or (status and status.strip().lower() != "all")
        )

        def _op(conn):
            with conn.cursor() as cur:
                # 1. Total date stats across entire date range
                cur.execute(f"""
                SELECT
                    COUNT(*),
                    COALESCE(SUM(CASE WHEN LOWER(status) = 'delivered' THEN 1 ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN LOWER(status) LIKE '%%transit%%' OR LOWER(status) LIKE '%%picked%%' OR LOWER(status) LIKE '%%out for%%' THEN 1 ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN LOWER(status) LIKE '%%fail%%' OR LOWER(status) LIKE '%%invalid%%' OR LOWER(status) LIKE '%%error%%' OR LOWER(status) LIKE '%%return%%' OR LOWER(status) LIKE '%%cancel%%' OR LOWER(status) LIKE '%%except%%' THEN 1 ELSE 0 END), 0)
                FROM tidb_shipments
                WHERE {base_where_sql};
                """, base_params)
                st_row = cur.fetchone()
                total_count = int(st_row[0] or 0)
                stats = {
                    "total": total_count,
                    "delivered": int(st_row[1] or 0),
                    "transit": int(st_row[2] or 0),
                    "failed": int(st_row[3] or 0),
                }

                # 2. Filtered count
                if has_filter:
                    cur.execute(f"SELECT COUNT(*) FROM tidb_shipments WHERE {filter_where_sql};", filter_params)
                    filtered_count = int(cur.fetchone()[0] or 0)
                else:
                    filtered_count = total_count

                # 3. Paginated rows for requested page
                cur.execute(f"""
                SELECT
                    id, sync_date, batch_id, batch_seq, module,
                    channel, seller_name, return_date, return_id, mp_date,
                    days_left, invoice_no, order_id, item_sku, amt,
                    tracking_number, courier, platform_status, status,
                    last_location, timestamp_val, last_sync, screenshot
                FROM tidb_shipments
                WHERE {filter_where_sql}
                ORDER BY sync_date DESC, batch_seq ASC, row_order ASC, id ASC
                LIMIT %s OFFSET %s;
                """, filter_params + [safe_limit, safe_offset])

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

                cls._record_usage(cur, rows_read=len(shipments), db_requests=1)
                page = (safe_offset // safe_limit) + 1
                total_pages = max(1, math.ceil(filtered_count / safe_limit))
                return {
                    "shipments": shipments,
                    "stats": stats,
                    "total_count": total_count,
                    "filtered_count": filtered_count,
                    "page": page,
                    "limit": safe_limit,
                    "total_pages": total_pages,
                    "has_more": (safe_offset + len(shipments)) < filtered_count,
                }

        return cls._run(_op)

    @classmethod
    def load_shipments_for_export(
        cls,
        start_date: str,
        end_date: str,
        module: str = "all",
        search: Optional[str] = None,
        courier: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50000,
    ) -> List[tuple]:
        """
        Load shipment rows formatted as 18-element tuples for streaming Excel export directly from TiDB.
        """
        if not cls.is_configured():
            return []

        cls.init_schema()
        mod_norm = (module or "all").strip().lower()
        s_date = start_date
        e_date = end_date or start_date
        if s_date > e_date:
            s_date, e_date = e_date, s_date

        safe_limit = max(1, min(int(limit or 50000), 100000))

        where_sql, params = cls._build_history_filter_clause(
            s_date, e_date, mod_norm, search, courier, status
        )

        def _op(conn):
            with conn.cursor() as cur:
                cur.execute(f"""
                SELECT
                    COALESCE(channel, ''),
                    COALESCE(seller_name, ''),
                    COALESCE(return_date, ''),
                    COALESCE(return_id, ''),
                    COALESCE(mp_date, ''),
                    COALESCE(days_left, ''),
                    COALESCE(invoice_no, ''),
                    COALESCE(order_id, ''),
                    COALESCE(item_sku, ''),
                    COALESCE(amt, ''),
                    COALESCE(tracking_number, ''),
                    COALESCE(courier, ''),
                    COALESCE(platform_status, ''),
                    COALESCE(status, 'Pending'),
                    COALESCE(last_location, 'Awaiting scan'),
                    COALESCE(timestamp_val, '-'),
                    COALESCE(last_sync, '-'),
                    COALESCE(screenshot, '-')
                FROM tidb_shipments
                WHERE {where_sql}
                ORDER BY sync_date DESC, batch_seq ASC, row_order ASC, id ASC
                LIMIT %s;
                """, params + [safe_limit])

                rows = cur.fetchall()
                cls._record_usage(cur, rows_read=len(rows), db_requests=1)
                return rows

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
                cls._record_usage(cur, rows_read=len(out), db_requests=1)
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
                deleted_cnt = int(cur.rowcount or 0)
                cls._record_usage(cur, rows_deleted=deleted_cnt, db_requests=1)
                return deleted_cnt

        deleted = cls._run(_op)
        return {
            "run_date_ist": ref_date.isoformat(),
            "cutoff_date": cutoff.isoformat(),
            "deleted_rows": int(deleted or 0),
        }

    @classmethod
    def delete_by_date_range(cls, start_date: str, end_date: Optional[str] = None, module: str = "all") -> dict:
        """Delete TiDB rows for a user-selected single date or From-To range (optionally scoped by module)."""
        s_date = (start_date or "").strip()
        e_date = (end_date or s_date).strip()
        if not s_date:
            raise ValueError("start_date is required")
        if s_date > e_date:
            s_date, e_date = e_date, s_date

        mod_norm = (module or "all").strip().lower()
        if not cls.is_configured():
            return {"start_date": s_date, "end_date": e_date, "module": mod_norm, "deleted_rows": 0}

        cls.init_schema()

        def _op(conn):
            with conn.cursor() as cur:
                if mod_norm in ("sale", "return"):
                    cur.execute(
                        "DELETE FROM tidb_shipments WHERE sync_date BETWEEN %s AND %s AND module = %s;",
                        (s_date, e_date, mod_norm),
                    )
                else:
                    cur.execute(
                        "DELETE FROM tidb_shipments WHERE sync_date BETWEEN %s AND %s;",
                        (s_date, e_date),
                    )
                deleted_cnt = int(cur.rowcount or 0)
                cls._record_usage(cur, rows_deleted=deleted_cnt, db_requests=1)
                return deleted_cnt

        deleted = cls._run(_op)
        return {
            "start_date": s_date,
            "end_date": e_date,
            "module": mod_norm,
            "deleted_rows": int(deleted or 0),
        }

    @classmethod
    def _fetch_cloud_api_summary(cls, force_refresh: bool = False) -> dict:
        """Query TiDB Cloud Serverless & Billing REST APIs (cached 180s) using HTTP Digest Auth."""
        pub = getattr(config, "TIDB_PUBLIC_KEY", "").strip()
        priv = getattr(config, "TIDB_PRIVATE_KEY", "").strip()
        cid = getattr(config, "TIDB_CLUSTER_ID", "").strip()
        if not pub or not priv:
            return {"enabled": False, "cluster": None, "billing": None}

        now = time.time()
        with cls._cloud_api_lock:
            cached = cls._cloud_api_cache.get("data")
            if not force_refresh and cached and (now - cls._cloud_api_cache.get("ts", 0.0) < 180):
                return cached

        auth = HTTPDigestAuth(pub, priv)
        cluster_info = None
        billing_info = None
        month_key = get_ist_today().strftime("%Y-%m")

        try:
            if cid:
                r = requests.get(f"https://serverless.tidbapi.com/v1beta1/clusters/{cid}", auth=auth, timeout=8)
                if r.status_code == 200:
                    c = r.json()
                    cluster_info = {
                        "id": c.get("clusterId") or cid,
                        "display_name": c.get("displayName") or "brandcentral-tracking",
                        "service_plan": c.get("servicePlan") or "Starter",
                        "state": c.get("state") or "ACTIVE",
                        "engine_type": c.get("engineType") or "POSTGRESQL_COMPATIBLE",
                        "region": (c.get("region") or {}).get("displayName") or (c.get("region") or {}).get("regionId") or "",
                    }
            else:
                r = requests.get("https://serverless.tidbapi.com/v1beta1/clusters", auth=auth, timeout=8)
                if r.status_code == 200:
                    clusters = r.json().get("clusters") or []
                    if clusters:
                        c = clusters[0]
                        cid = c.get("clusterId") or ""
                        cluster_info = {
                            "id": cid,
                            "display_name": c.get("displayName") or "",
                            "service_plan": c.get("servicePlan") or "Starter",
                            "state": c.get("state") or "ACTIVE",
                            "engine_type": c.get("engineType") or "",
                            "region": (c.get("region") or {}).get("displayName") or "",
                        }
        except Exception as e:
            print(f"[TiDB Cloud API] Cluster check warning: {e}")

        try:
            b_url = (
                f"https://billing.tidbapi.com/v1beta1/bills/{month_key}/clusters/{cid}"
                if cid else f"https://billing.tidbapi.com/v1beta1/bills/{month_key}"
            )
            br = requests.get(b_url, auth=auth, timeout=8)
            if br.status_code == 200:
                ov = br.json().get("overview") or {}
                billing_info = {
                    "billed_month": ov.get("billedMonth") or month_key,
                    "running_total": ov.get("runningTotal") or "0",
                    "total_cost": ov.get("totalCost") or "0",
                    "credits": ov.get("credits") or "0",
                }
        except Exception as e:
            print(f"[TiDB Cloud API] Billing check warning: {e}")

        result = {"enabled": True, "cluster": cluster_info, "billing": billing_info}
        with cls._cloud_api_lock:
            cls._cloud_api_cache = {"ts": time.time(), "data": result}
        return result

    @classmethod
    def get_quota_and_usage_stats(cls, force_refresh: bool = False) -> dict:
        """
        Return live TiDB row-storage usage vs 50 GiB free quota, monthly write/read activity,
        and TiDB Cloud cluster + billing metadata from API keys.
        """
        month_key = get_ist_today().strftime("%Y-%m")
        limit_gib = 50.0
        limit_bytes = int(limit_gib * (1024 ** 3))
        ru_limit = 500_000_000

        empty_payload = {
            "tidb_enabled": cls.is_configured(),
            "cloud_api_enabled": bool(getattr(config, "TIDB_PUBLIC_KEY", "") and getattr(config, "TIDB_PRIVATE_KEY", "")),
            "cluster": None,
            "billing": None,
            "storage": {
                "limit_gib": limit_gib,
                "used_bytes": 0,
                "used_mb": 0.0,
                "used_gib": 0.0,
                "remaining_gib": limit_gib,
                "used_pct": 0.0,
                "total_saved_rows": 0,
            },
            "usage": {
                "usage_month": month_key,
                "rows_written": 0,
                "rows_read": 0,
                "rows_deleted": 0,
                "db_requests": 0,
                "bytes_written": 0,
                "mb_written": 0.0,
                "est_ru_used": 0,
                "ru_limit": ru_limit,
                "ru_remaining": ru_limit,
            },
        }
        if not cls.is_configured():
            return empty_payload

        cls.init_schema()

        def _op(conn):
            with conn.cursor() as cur:
                cur.execute("""
                SELECT
                    COUNT(*),
                    COALESCE(SUM(
                        LENGTH(COALESCE(channel,'')) + LENGTH(COALESCE(seller_name,'')) +
                        LENGTH(COALESCE(return_date,'')) + LENGTH(COALESCE(return_id,'')) +
                        LENGTH(COALESCE(mp_date,'')) + LENGTH(COALESCE(days_left,'')) +
                        LENGTH(COALESCE(invoice_no,'')) + LENGTH(COALESCE(order_id,'')) +
                        LENGTH(COALESCE(item_sku,'')) + LENGTH(COALESCE(amt,'')) +
                        LENGTH(COALESCE(tracking_number,'')) + LENGTH(COALESCE(courier,'')) +
                        LENGTH(COALESCE(platform_status,'')) + LENGTH(COALESCE(status,'')) +
                        LENGTH(COALESCE(last_location,'')) + LENGTH(COALESCE(timestamp_val,'')) +
                        LENGTH(COALESCE(last_sync,'')) + LENGTH(COALESCE(screenshot,'')) +
                        LENGTH(COALESCE(events_json,'')) + LENGTH(COALESCE(batch_id,'')) + 220
                    ), 0)
                FROM tidb_shipments;
                """)
                s_row = cur.fetchone()
                total_rows = int(s_row[0] or 0)
                used_bytes = int(s_row[1] or 0)

                cur.execute("""
                SELECT rows_written, rows_read, rows_deleted, db_requests, bytes_written
                FROM tidb_monthly_usage
                WHERE usage_month = %s
                LIMIT 1;
                """, (month_key,))
                u_row = cur.fetchone()
                return total_rows, used_bytes, u_row

        total_rows, used_bytes, u_row = cls._run(_op)
        used_mb = round(used_bytes / (1024 ** 2), 3)
        used_gib = round(used_bytes / (1024 ** 3), 5)
        remaining_gib = round(max(0.0, limit_gib - (used_bytes / (1024 ** 3))), 4)
        used_pct = round(min(100.0, (used_bytes / limit_bytes) * 100.0), 4)

        rows_written = int(u_row[0] or 0) if u_row else 0
        rows_read = int(u_row[1] or 0) if u_row else 0
        rows_deleted = int(u_row[2] or 0) if u_row else 0
        db_requests = int(u_row[3] or 0) if u_row else 0
        bytes_written = int(u_row[4] or 0) if u_row else 0
        mb_written = round(bytes_written / (1024 ** 2), 3)
        est_ru_used = max(db_requests, rows_written * 2 + (rows_read // 20) + rows_deleted)
        ru_remaining = max(0, ru_limit - est_ru_used)

        cloud_summary = cls._fetch_cloud_api_summary(force_refresh=force_refresh)

        return {
            "tidb_enabled": True,
            "cloud_api_enabled": bool(cloud_summary.get("enabled")),
            "cluster": cloud_summary.get("cluster"),
            "billing": cloud_summary.get("billing"),
            "storage": {
                "limit_gib": limit_gib,
                "used_bytes": used_bytes,
                "used_mb": used_mb,
                "used_gib": used_gib,
                "remaining_gib": remaining_gib,
                "used_pct": used_pct,
                "total_saved_rows": total_rows,
            },
            "usage": {
                "usage_month": month_key,
                "rows_written": rows_written,
                "rows_read": rows_read,
                "rows_deleted": rows_deleted,
                "db_requests": db_requests,
                "bytes_written": bytes_written,
                "mb_written": mb_written,
                "est_ru_used": est_ru_used,
                "ru_limit": ru_limit,
                "ru_remaining": ru_remaining,
            },
        }
