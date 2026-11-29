import os
import sys
import uuid
import json
import csv
import io
import zipfile
from datetime import datetime
import time
import asyncio
import sqlite3
from typing import List, Optional, Dict
from pydantic import BaseModel
import pandas as pd

# Set event loop policy on Windows for Playwright subprocess support
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from services.tracking_service import TrackingService
from services.tidb_service import TiDBService, get_ist_today
from scrapers.factory import ScraperFactory
import config
from config import USERS, SECRET_KEY

app = FastAPI(title="TrackShip API")

# Enable GZip compression for all responses > 1000 bytes (reduces JSON & text payload by 80-95%)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Allow CORS for development ease
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_no_cache_headers(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path.lower()
    if "/screenshots/" in path:
        # Cache static screenshot images for 1 day
        response.headers["Cache-Control"] = "public, max-age=86400"
    elif path.endswith(".js") or path.endswith(".css"):
        # Allow browser caching with conditional revalidation (ETag/304)
        response.headers["Cache-Control"] = "no-cache"
    elif path.endswith(".html") or path == "/":
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    return response

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
SCREENSHOTS_DIR = os.path.join(STATIC_DIR, "screenshots")
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
DB_PATH = os.path.join(BASE_DIR, "tracking.db")

# Ensure folders exist
os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(OUTPUTS_DIR, exist_ok=True)
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

def get_courier_direct_url(courier: str, awb: str) -> str:
    c = (courier or "").lower()
    awb_upper = (awb or "").upper().strip()
    if "shadowfax" in c or awb_upper.startswith("SF") or awb_upper.startswith("R"):
        return f"https://trackcourier.io/track-and-trace/shadowfax/{awb}"
    elif "delhivery" in c:
        return f"https://www.delhivery.com/track/package/{awb}"
    elif "bluedart" in c or "blue dart" in c:
        return f"https://www.bluedart.com/tracking"
    elif "ekart" in c or "ekl" in c or "myntra" in c or awb_upper.startswith("FMP") or awb_upper.startswith("EKART") or awb_upper.startswith("MY"):
        return f"https://www.ekartlogistics.com/ekartlogistics-web/shipmenttrack/{awb}"
    elif "xpressbees" in c:
        return f"https://www.xpressbees.com/track?isawb=Yes&trackid={awb}"
    elif "dtdc" in c:
        return f"https://www.dtdc.in/tracking.asp"
    elif "ecom" in c:
        return f"https://ecomexpress.in/tracking/?awb_field={awb}"
    elif "india post" in c or "indiapost" in c:
        return f"https://www.indiapost.gov.in/_layouts/15/dop.portal.tracking/trackconsignment.aspx"
    else:
        return f"https://www.delhivery.com/track/package/{awb}"

@app.get('/static/screenshots/{filename}')
async def serve_screenshot(filename: str):
    """
    Intelligent screenshot server:
    1. Returns cached screenshot if present on disk.
    2. If missing (e.g. Render server restarted/slept), tries live-capturing screenshot.
    3. If capture fails or times out, seamlessly redirects to live official courier tracking page.
    Never returns 404!
    """
    raw_name = filename.replace(".png", "").strip()
    courier = ""
    if "_" in raw_name:
        parts = raw_name.rsplit("_", 1)
        awb = parts[0].strip()
        courier_hint = parts[1].strip()
        for known in ["Delhivery", "Shadowfax", "Xpressbees", "Ekart", "BlueDart"]:
            if known.lower() == courier_hint.lower():
                courier = known
                break
    else:
        awb = raw_name

    file_path = os.path.join(SCREENSHOTS_DIR, filename)
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type="image/png")

    # Check if any matching screenshot file already exists for this AWB
    try:
        if os.path.exists(SCREENSHOTS_DIR):
            for existing in os.listdir(SCREENSHOTS_DIR):
                if (existing.startswith(f"{awb}_") or existing == f"{awb}.png") and existing.endswith(".png"):
                    found_path = os.path.join(SCREENSHOTS_DIR, existing)
                    if os.path.exists(found_path):
                        return FileResponse(found_path, media_type="image/png")
    except Exception:
        pass

    # Identify courier if not yet resolved
    if not courier:
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("SELECT courier FROM shipments WHERE tracking_number = ? LIMIT 1", (awb,))
            row = cursor.fetchone()
            if row and row[0]:
                courier = row[0]
            conn.close()
        except Exception:
            pass
        
    if not courier:
        awb_upper = awb.upper()
        if awb_upper.startswith("R") or awb_upper.startswith("SF"):
            courier = "Shadowfax"
        elif awb_upper.startswith("FMP") or awb_upper.startswith("EKART") or awb_upper.startswith("MY"):
            courier = "Ekart"
        elif awb_upper.startswith("X") or (awb.isdigit() and len(awb) == 14 and awb.startswith("14")):
            courier = "Xpressbees"
        elif awb.isdigit() and len(awb) in [12, 13, 14, 15]:
            courier = "Delhivery"
        elif len(awb) in [8, 9, 10, 11] and awb.isdigit():
            courier = "BlueDart"
        else:
            courier = "Delhivery"

    # Attempt on-demand capture with sufficient time for official rendering
    scraper = ScraperFactory.get_scraper(courier)
    if scraper:
        try:
            res = await asyncio.wait_for(scraper.track(awb, capture_screenshot=True), timeout=70.0)
            ss_url = res.get("screenshot", "")
            if ss_url and ss_url != "-":
                ss_filename = os.path.basename(ss_url)
                captured_path = os.path.join(SCREENSHOTS_DIR, ss_filename)
                if os.path.exists(captured_path):
                    return FileResponse(captured_path, media_type="image/png")
            if os.path.exists(file_path):
                return FileResponse(file_path, media_type="image/png")
        except Exception as e:
            print(f"On-demand screenshot capture failed for {awb}: {e}")

    # Fallback to official tracking URL so clicking link in Excel always works
    direct_url = get_courier_direct_url(courier, awb)
    return RedirectResponse(url=direct_url, status_code=307)

@app.get('/download/{filename}')
async def download_single_file(filename: str):
    file_path = os.path.join(SCREENSHOTS_DIR, filename)
    if os.path.exists(file_path):
        return FileResponse(file_path, filename=filename, media_type="image/png")
    raise HTTPException(status_code=404, detail="File not found")

# Mount static folder
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    conn.execute("PRAGMA foreign_keys = ON;")
    cursor = conn.cursor()
    # Create tasks table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        task_id TEXT PRIMARY KEY,
        status TEXT,
        progress INTEGER,
        current_action TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    # Create shipments table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS shipments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT,
        channel TEXT,
        seller_name TEXT,
        return_date TEXT,
        return_id TEXT,
        mp_date TEXT,
        days_left TEXT,
        invoice_no TEXT,
        order_id TEXT,
        item_sku TEXT,
        amt TEXT,
        tracking_number TEXT,
        courier TEXT,
        platform_status TEXT,
        status TEXT,
        last_location TEXT,
        timestamp TEXT,
        last_sync TEXT,
        screenshot TEXT,
        FOREIGN KEY(task_id) REFERENCES tasks(task_id) ON DELETE CASCADE
    );
    """)
    # Migration step to add new columns if table already exists
    for col in ["last_sync", "invoice_no", "order_id", "item_sku", "amt", "screenshot", "platform_status", "channel", "seller_name", "return_date", "return_id", "mp_date", "days_left", "raw_data", "module", "batch_id", "sync_date"]:
        try:
            cursor.execute(f"ALTER TABLE shipments ADD COLUMN {col} TEXT;")
        except sqlite3.OperationalError:
            pass
    try:
        cursor.execute("ALTER TABLE tasks ADD COLUMN module TEXT DEFAULT 'general';")
    except sqlite3.OperationalError:
        pass
    # Create logs table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT,
        message TEXT,
        level TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(task_id) REFERENCES tasks(task_id) ON DELETE CASCADE
    );
    """)
    # Create api_usage table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS api_usage (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    # Prune task data older than 24 hours
    cursor.execute("DELETE FROM tasks WHERE created_at < datetime('now', '-24 hours');")
    conn.commit()
    conn.close()

# Initialize DB on startup
init_db()
try:
    TiDBService.init_schema()
except Exception as _tidb_init_err:
    print(f"[TiDB] Startup schema note: {_tidb_init_err}")

class StartTrackRequest(BaseModel):
    task_id: str
    shipments: Optional[List[dict]] = None
    capture_screenshot: Optional[bool] = False
    selected_tracking_numbers: Optional[List[str]] = None
    is_resume: Optional[bool] = False
    completed_offset: Optional[int] = None
    grand_total: Optional[int] = None
    module: Optional[str] = None

class StopTrackingRequest(BaseModel):
    task_id: str

class DownloadScreenshotsRequest(BaseModel):
    task_id: Optional[str] = None
    tracking_numbers: Optional[List[str]] = None

class SyncSingleRequest(BaseModel):
    task_id: str
    tracking_number: str
    courier: str
    channel: Optional[str] = ""
    seller_name: Optional[str] = ""
    return_date: Optional[str] = ""
    return_id: Optional[str] = ""
    mp_date: Optional[str] = ""
    days_left: Optional[str] = ""
    invoice_no: Optional[str] = ""
    order_id: Optional[str] = ""
    item_sku: Optional[str] = ""
    amt: Optional[str] = ""
    platform_status: Optional[str] = ""
    batch_id: Optional[str] = ""
    module: Optional[str] = "sale"
    capture_screenshot: Optional[bool] = False

class LoginRequest(BaseModel):
    username: str
    password: str

class RestoreTaskRequest(BaseModel):
    task_id: str
    shipments: List[dict]
    module: Optional[str] = "general"

class ExportDirectRequest(BaseModel):
    task_id: Optional[str] = "export"
    shipments: List[dict]

@app.post('/api/login')
async def api_login(body: LoginRequest):
    username = body.username.strip().lower()
    password = body.password.strip()
    
    user_info = None
    for u_email, u_data in USERS.items():
        if u_email.lower() == username and u_data["password"] == password:
            user_info = {
                "username": u_email,
                "role": u_data["role"],
                "name": u_data["name"]
            }
            break
            
    if not user_info:
        raise HTTPException(status_code=401, detail="Invalid Email or Password")
        
    import hashlib
    token_str = f"{username}:{user_info['role']}:{SECRET_KEY}"
    token = hashlib.sha256(token_str.encode()).hexdigest()
    return {
        "success": True,
        "token": token,
        "user": user_info
    }

@app.get('/')
def root():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"), headers={"Cache-Control": "no-cache, must-revalidate"})

def clean_date_str(val) -> str:
    if not val or pd.isna(val):
        return ""
    s = str(val).strip()
    if s.endswith(" 00:00:00"):
        s = s[:-9].strip()
    if len(s) == 10 and s[4] == '-' and s[7] == '-':
        parts = s.split("-")
        return f"{parts[2]}-{parts[1]}-{parts[0]}"
    return s

def clean_numeric_str(val) -> str:
    """Normalize numeric IDs/AWBs without losing precision on long digit strings."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "null"):
        return ""
    if s.isdigit():
        return s
    if s.endswith(".0") and s[:-2].lstrip("-").isdigit():
        return s[:-2]
    if 'e' in s.lower():
        try:
            fval = float(s)
            return str(int(fval)) if fval.is_integer() else f"{fval:.0f}"
        except ValueError:
            pass
    if '.' in s:
        try:
            fval = float(s)
            if fval.is_integer():
                return str(int(fval))
        except ValueError:
            pass
    return s

def clean_tracking_number(awb_val) -> str:
    return clean_numeric_str(awb_val)

def normalize_awb_key(awb_val) -> str:
    if awb_val is None or (isinstance(awb_val, float) and pd.isna(awb_val)):
        return ""
    s = str(awb_val).strip().upper()
    if s.endswith(".0"):
        s = s[:-2]
    # Keep only alphanumeric characters (removes spaces, hyphens, slashes, etc.)
    return "".join(c for c in s if c.isalnum())

def find_col_value(row, aliases) -> str:
    # Normalized search over row keys
    row_dict = {str(k).strip().lower(): v for k, v in row.items()}
    for alias in aliases:
        norm_alias = alias.strip().lower()
        if norm_alias in row_dict:
            val = row_dict[norm_alias]
            if pd.notna(val):
                return str(val).strip()
    return ""

def normalize_courier_name(raw_courier: str, awb: str = "") -> str:
    name = str(raw_courier or "").lower().replace(" ", "").replace("-", "").replace("_", "")
    awb_clean = str(awb or "").upper().strip()
    
    # 1. If courier name was written in the uploaded sheet
    if any(k in name for k in ["xpress", "xpess", "xpes", "xbees", "xb"]):
        return "Xpressbees"
    elif any(k in name for k in ["shadowfax", "shadofex", "shadofax", "shadow", "shado", "sf"]):
        return "Shadowfax"
    elif any(k in name for k in ["delhivery", "delivery", "dlv", "delh"]):
        return "Delhivery"
    elif any(k in name for k in ["bluedart", "blue", "bdart", "blue dart"]):
        return "BlueDart"
    elif any(k in name for k in ["ekart", "ekl", "myntra", "mysc"]):
        return "Ekart"
        
    # 2. Smart auto-detection by AWB length and starting prefix rules
    if awb_clean:
        awb_len = len(awb_clean)
        p2 = awb_clean[:2]

        # 1. BlueDart: Length 11, prefix in ('75', '76', '65', '78', '82')
        if awb_len == 11 and p2 in ['75', '76', '65', '78', '82']:
            return "BlueDart"

        # 2. Delhivery: 15 (21, 19), 13 (59, 48), 14 (59)
        if (awb_len == 15 and p2 in ['21', '19']) or \
           (awb_len == 13 and p2 in ['59', '48']) or \
           (awb_len == 14 and p2 == '59'):
            return "Delhivery"

        # 3. Ekart: 14 (MY, FM)
        if awb_len == 14 and p2 in ['MY', 'FM']:
            return "Ekart"

        # 4. Shadowfax: 14 (R2, R1), 15 (SF), 12 (R2), 13 (SF), 11 (RT)
        if (awb_len == 14 and p2 in ['R2', 'R1']) or \
           (awb_len == 15 and p2 == 'SF') or \
           (awb_len == 12 and p2 == 'R2') or \
           (awb_len == 13 and p2 == 'SF') or \
           (awb_len == 11 and p2 == 'RT'):
            return "Shadowfax"

        # 5. Xpressbees: 13 (23), 14 (13)
        if (awb_len == 13 and p2 == '23') or \
           (awb_len == 14 and p2 == '13'):
            return "Xpressbees"

    # If raw_courier was specified but not in 5 main partners, keep its title
    if raw_courier and str(raw_courier).strip().lower() not in ["-", "", "none", "nan", "null"]:
        return str(raw_courier).strip().title()

    # Otherwise mark as Unassigned so system prompts the user
    return "Unassigned"

UPLOAD_HEADER_KEYWORDS = {
    'channel', 'channels', 'sales channel', 'platform',
    'seller name', 'seller_name', 'seller', 'vendor', 'sellername',
    'return date', 'return_date', 'ret date', 'ret_date',
    'return id', 'return_id', 'returnid', 'ret id', 'ret_id',
    'mp date', 'mp_date', 'marketplace date',
    'days left', 'days_left', 'day left', 'day_left',
    'invoice no', 'invoice_no', 'invoice no.', 'invoice', 'fwd invoice no',
    'order id', 'order_id', 'orderid', 'fwd seller order id',
    'item sku', 'item_sku', 'itemsku', 'sku',
    'amt', 'amt.', 'amount',
    'awb', 'awb no', 'awb no.', 'awb number', 'tracking number', 'tracking_number', 'tracking no', 'tracking_no',
    'courier', 'courier partner', 'courier_partner', 'courier name',
    'platform status', 'platform_status', 'status'
}

def _read_raw_table(contents: bytes, ext: str) -> List[List[str]]:
    """Read CSV, XLSX, or legacy/compatibility XLS bytes into normalized string rows."""
    if ext == '.csv':
        try:
            decoded = contents.decode('utf-8-sig')
        except UnicodeDecodeError:
            decoded = contents.decode('latin-1')
        return [[str(c).strip() for c in row] for row in csv.reader(io.StringIO(decoded))]

    try:
        df = pd.read_excel(io.BytesIO(contents), header=None, dtype=str)
        return [
            ["" if pd.isna(val) else str(val).strip() for val in row]
            for row in df.values.tolist()
        ]
    except Exception:
        if ext != '.xls':
            raise

    # Legacy/compatibility .xls exports (e.g. DropshipRTVDetails) can trigger CompDocError
    import xlrd
    wb = xlrd.open_workbook(file_contents=contents, ignore_workbook_corruption=True)
    sh = wb.sheet_by_index(0)
    rows: List[List[str]] = []
    for r in range(sh.nrows):
        row_vals: List[str] = []
        for c in range(sh.ncols):
            ctype = sh.cell_type(r, c)
            val = sh.cell_value(r, c)
            if ctype == xlrd.XL_CELL_DATE:
                try:
                    dt = xlrd.xldate_as_datetime(val, wb.datemode)
                    row_vals.append(dt.strftime("%Y-%m-%d"))
                except Exception:
                    row_vals.append(str(val).strip())
            elif ctype == xlrd.XL_CELL_NUMBER:
                row_vals.append(str(int(val)) if float(val).is_integer() else str(val).strip())
            else:
                row_vals.append(str(val).strip())
        rows.append(row_vals)
    return rows

def _extract_row_dicts(raw_rows: List[List[str]]) -> tuple[List[dict], bool]:
    """Detect header row (handles title banners) and identify Dropship RTV reports."""
    if not raw_rows:
        return [], False

    best_idx = 0
    best_score = -1
    for idx, row in enumerate(raw_rows[:10]):
        score = sum(1 for cell in row if cell.strip().lower() in UPLOAD_HEADER_KEYWORDS)
        if score > best_score:
            best_score = score
            best_idx = idx

    headers = [str(cell).strip() for cell in raw_rows[best_idx]]
    header_set = {h.lower() for h in headers if h}
    pre_header_text = " ".join(
        cell.lower() for row in raw_rows[:best_idx] for cell in row if cell
    )
    has_rtv_columns = (
        'days left' in header_set
        and any(col in header_set for col in ('fwd invoice no', 'fwd seller order id', 'fwd awb', 'tracking no'))
    )
    is_rtv_report = ("dropship rtv" in pre_header_text) or has_rtv_columns

    row_dicts: List[dict] = []
    for row in raw_rows[best_idx + 1:]:
        if not any(str(cell).strip() for cell in row):
            continue
        row_dict = {
            headers[i]: row[i]
            for i in range(min(len(headers), len(row)))
            if headers[i]
        }
        row_dicts.append(row_dict)
    return row_dicts, is_rtv_report

@app.post('/api/upload')
async def upload_file(file: UploadFile = File(...), module: str = Form("general")):
    filename = file.filename
    ext = os.path.splitext(filename)[1].lower()
    
    if ext not in ['.csv', '.xlsx', '.xls']:
        raise HTTPException(status_code=400, detail="Unsupported file format. Please upload CSV or Excel.")

    contents = await file.read()
    shipments = []

    channel_aliases = ['channel', 'channels', 'sales channel', 'platform']
    seller_name_aliases = ['seller name', 'seller_name', 'seller', 'vendor', 'sellername']
    return_date_aliases = ['return date', 'return_date', 'ret date', 'ret_date', 'retum date', 'retum_date', 'retum', 'return_dt', 'ret_dt']
    return_id_aliases = ['return id', 'return_id', 'returnid', 'ret id', 'ret_id', 'return order id', 'return_order_id', 'ret_order_id', 'return #', 'ret #']
    mp_date_aliases = ['mp date', 'mp_date', 'marketplace date', 'mp date.', 'marketplace_date']
    days_left_aliases = ['days left', 'days_left', 'days', 'daysleft', 'day left', 'day_left']
    invoice_aliases = ['invoice no', 'invoice_no', 'invoice no.', 'fwd invoice no', 'invoice', 'invoice number', 'inv no', 'inv_no', 'invoice#', 'inv']
    order_id_aliases = ['order id', 'order_id', 'orderid', 'fwd seller order id', 'order no', 'order_no', 'order no.', 'order number', 'order #', 'suborder id', 'suborder_id']
    item_sku_aliases = ['item sku', 'item_sku', 'itemsku', 'sku', 'sku id', 'sku_id', 'product sku', 'seller sku', 'style id']
    amt_aliases = ['amt', 'amt.', 'amount', 'invoice amt', 'total amt', 'order amt', 'price', 'value', 'net amt']
    awb_aliases = ['awb', 'awb no', 'awb no.', 'awb number', 'tracking number', 'tracking_number', 'tracking no', 'tracking_no', 'tracking #', 'waybill']
    courier_aliases = ['courier', 'courier partner', 'courier_partner', 'courier name', 'courier_name', 'partner', 'logistic', 'logistics']
    platform_status_aliases = ['platform status', 'platform_status', 'order status', 'order_status', 'platform status name', 'platform_status_name', 'status']

    is_rtv_report = False
    total_source_rows = 0

    try:
        raw_rows = _read_raw_table(contents, ext)
        row_dicts, is_rtv_report = _extract_row_dicts(raw_rows)
        total_source_rows = len(row_dicts)

        for row in row_dicts:
            days_left = find_col_value(row, days_left_aliases)
            awb = find_col_value(row, awb_aliases)
            if not awb or not str(awb).strip():
                continue

            clean_awb = clean_tracking_number(awb)
            if not clean_awb:
                continue

            channel = find_col_value(row, channel_aliases)
            seller_name = find_col_value(row, seller_name_aliases)
            return_date = clean_date_str(find_col_value(row, return_date_aliases))
            return_id = clean_numeric_str(find_col_value(row, return_id_aliases))
            mp_date = clean_date_str(find_col_value(row, mp_date_aliases))
            invoice = find_col_value(row, invoice_aliases)
            order_id = clean_numeric_str(find_col_value(row, order_id_aliases))
            item_sku = find_col_value(row, item_sku_aliases)
            amt = "" if is_rtv_report else find_col_value(row, amt_aliases)
            courier = find_col_value(row, courier_aliases)
            platform_status = find_col_value(row, platform_status_aliases)
            norm_courier = normalize_courier_name(courier, clean_awb)

            shipments.append({
                "channel": channel,
                "seller_name": seller_name,
                "return_date": return_date,
                "return_id": return_id,
                "mp_date": mp_date,
                "days_left": days_left,
                "invoice_no": invoice,
                "order_id": order_id,
                "item_sku": item_sku,
                "amt": amt,
                "tracking_number": clean_awb,
                "courier": norm_courier,
                "platform_status": platform_status,
                "status": "Pending",
                "last_location": "Awaiting scan",
                "timestamp": "-",
                "last_sync": "-",
                "screenshot": "-"
            })

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error parsing tracking sheet: {str(e)}")

    if not shipments:
        raise HTTPException(status_code=400, detail="No tracking numbers found in the uploaded sheet. Please check headers (AWB, Courier).")

    task_id = str(uuid.uuid4())
    
    # Save upload to database
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO tasks (task_id, status, progress, current_action, module) VALUES (?, ?, ?, ?, ?)", (task_id, "pending", 0, "Ready to start", module))
    
    cursor.executemany("""
    INSERT INTO shipments (task_id, channel, seller_name, return_date, return_id, mp_date, days_left, invoice_no, order_id, item_sku, amt, tracking_number, courier, platform_status, status, last_location, timestamp, last_sync, screenshot, module)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        (
            task_id,
            s.get("channel", ""),
            s.get("seller_name", ""),
            s.get("return_date", ""),
            s.get("return_id", ""),
            s.get("mp_date", ""),
            s.get("days_left", ""),
            s.get("invoice_no", ""),
            s.get("order_id", ""),
            s.get("item_sku", ""),
            s.get("amt", ""),
            s["tracking_number"],
            s["courier"],
            s.get("platform_status", ""),
            s["status"],
            s["last_location"],
            s["timestamp"],
            "-",
            "-",
            module
        )
        for s in shipments
    ])
        
    if is_rtv_report:
        cursor.execute("INSERT INTO logs (task_id, message, level) VALUES (?, ?, ?)", (task_id, f"Auto-detected Dropship RTV sheet ({filename}). Loaded all {len(shipments)} records from {total_source_rows} rows.", "success"))
    else:
        cursor.execute("INSERT INTO logs (task_id, message, level) VALUES (?, ?, ?)", (task_id, f"Successfully parsed {filename}. Found {len(shipments)} records.", "success"))
    cursor.execute("INSERT INTO logs (task_id, message, level) VALUES (?, ?, ?)", (task_id, "Ready to begin courier web scraping simulation.", "info"))
    
    # Get today's API calls count
    cursor.execute("SELECT COUNT(*) FROM api_usage WHERE timestamp >= datetime('now', 'start of day');")
    today_api_calls = cursor.fetchone()[0]

    conn.commit()
    conn.close()

    # Calculate stats
    delivered = sum(1 for s in shipments if s["status"].lower() == "delivered")
    transit = sum(1 for s in shipments if s["status"].lower() in ["in transit", "out for delivery", "picked up", "out for pickup"])
    failed = sum(1 for s in shipments if "failed" in s["status"].lower() or "invalid" in s["status"].lower() or "error" in s["status"].lower())

    stats = {
        "total": len(shipments),
        "delivered": delivered,
        "transit": transit,
        "failed": failed,
        "api_calls": today_api_calls
    }

    unassigned_count = sum(1 for s in shipments if s.get("courier") == "Unassigned")

    return {
        "task_id": task_id,
        "shipments": shipments,
        "stats": stats,
        "module": module,
        "unassigned_count": unassigned_count,
        "is_rtv_report": is_rtv_report,
        "total_source_rows": total_source_rows
    }


class AssignCourierRequest(BaseModel):
    task_id: str
    courier: str
    tracking_numbers: Optional[List[str]] = None

@app.post('/api/shipments/assign_courier')
async def assign_courier(body: AssignCourierRequest):
    task_id = body.task_id
    courier = body.courier.strip()
    for std in ["Delhivery", "Shadowfax", "Xpressbees", "Ekart", "BlueDart"]:
        if std.lower() == courier.lower():
            courier = std
            break
            
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    if body.tracking_numbers and len(body.tracking_numbers) > 0:
        placeholders = ','.join('?' for _ in body.tracking_numbers)
        cursor.execute(f"UPDATE shipments SET courier = ? WHERE task_id = ? AND tracking_number IN ({placeholders})", (courier, task_id, *body.tracking_numbers))
    else:
        cursor.execute("UPDATE shipments SET courier = ? WHERE task_id = ? AND (courier = 'Unassigned' OR courier = '' OR courier IS NULL)", (courier, task_id))
    conn.commit()
    conn.close()
    return {"status": "success", "courier": courier}


# Active running tracking tasks registry (to support immediate cancellation on Clear/Stop)
active_running_tasks: Dict[str, asyncio.Task] = {}
task_module_map: Dict[str, str] = {}
task_delta_updates: Dict[str, List[dict]] = {}

# Real background task runner calling TrackingService
async def run_tracking_simulation(task_id: str, capture_screenshot: bool = False, selected_tracking_numbers: Optional[List[str]] = None, is_resume: bool = False, req_completed_offset: Optional[int] = None, req_grand_total: Optional[int] = None):
    # Retrieve shipments from database
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    cursor = conn.cursor()
    cursor.execute("SELECT tracking_number, courier, status, last_location, timestamp, last_sync, screenshot, channel, seller_name, return_date, return_id, mp_date, days_left, invoice_no, order_id, item_sku, amt, platform_status, batch_id, sync_date FROM shipments WHERE task_id = ?", (task_id,))
    rows = cursor.fetchall()
    cursor.execute("SELECT module FROM tasks WHERE task_id = ?", (task_id,))
    mod_row = cursor.fetchone()
    task_mod = (mod_row[0] if mod_row and mod_row[0] else "sale").lower()
    conn.close()
    
    shipments = []
    for r in rows:
        shipments.append({
            "tracking_number": r[0],
            "courier": r[1],
            "status": r[2],
            "last_location": r[3],
            "timestamp": r[4],
            "last_sync": r[5] or "-",
            "screenshot": r[6] or "-",
            "channel": r[7] or "",
            "seller_name": r[8] or "",
            "return_date": r[9] or "",
            "return_id": r[10] or "",
            "mp_date": r[11] or "",
            "days_left": r[12] or "",
            "invoice_no": r[13] or "",
            "order_id": r[14] or "",
            "item_sku": r[15] or "",
            "amt": r[16] or "",
            "platform_status": r[17] or "",
            "batch_id": r[18] or task_id,
            "sync_date": r[19] or ""
        })

    if selected_tracking_numbers:
        selected_clean = [str(x).strip() for x in selected_tracking_numbers if x and str(x).strip()]
        selected_keys = {normalize_awb_key(x) for x in selected_clean if normalize_awb_key(x)}
        
        # 1. Match by normalized alphanumeric key
        shipments_to_track = [
            s for s in shipments 
            if normalize_awb_key(s.get("tracking_number")) in selected_keys
        ]
        
        # 2. Secondary fallback: exact string or clean_tracking_number match
        if not shipments_to_track:
            cleaned_set = {clean_tracking_number(x) for x in selected_clean}
            shipments_to_track = [
                s for s in shipments 
                if clean_tracking_number(s.get("tracking_number")) in cleaned_set or str(s.get("tracking_number", "")).strip() in selected_clean
            ]

        # STRICT SAFETY: Under NO circumstances fall back to all shipments if selective was requested!
        if not shipments_to_track:
            print(f"[TRACKING WARNING] {len(selected_tracking_numbers)} selected AWBs requested but none matched {len(shipments)} records in DB. Halting to prevent full sync.")
            conn = sqlite3.connect(DB_PATH, timeout=30.0)
            conn.execute("UPDATE tasks SET status = ?, progress = 100, current_action = ? WHERE task_id = ?", ("completed", "Selected shipments not found in task", task_id))
            conn.execute("INSERT INTO logs (task_id, message, level) VALUES (?, ?, ?)", (task_id, f"None of the {len(selected_tracking_numbers)} selected shipments were found in task records.", "error"))
            conn.commit()
            conn.close()
            return
    else:
        shipments_to_track = shipments

    if not shipments_to_track:
        conn = sqlite3.connect(DB_PATH, timeout=30.0)
        conn.execute("UPDATE tasks SET status = ?, progress = 100, current_action = ? WHERE task_id = ?", ("completed", "No shipments to process", task_id))
        conn.commit()
        conn.close()
        return
        
    # Explicitly set status to running for this tracking session
    if is_resume and req_grand_total is not None and req_completed_offset is not None:
        completed_offset = max(0, req_completed_offset)
        grand_total = max(len(shipments_to_track) + completed_offset, req_grand_total)
    else:
        completed_offset = max(0, len(shipments) - len(shipments_to_track)) if is_resume else 0
        grand_total = len(shipments) if is_resume else len(shipments_to_track)
    initial_pct = min(99, int((completed_offset / grand_total) * 100)) if (is_resume and grand_total > 0) else 0
    start_action = f"Resuming sync ({completed_offset}/{grand_total})..." if is_resume else f"Tracking {len(shipments_to_track)} shipments..."

    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute("UPDATE tasks SET status = ?, progress = ?, current_action = ? WHERE task_id = ?", ("running", initial_pct, start_action, task_id))
    conn.commit()
    conn.close()

    # Ensure fresh upload batches exist in TiDB before tracking updates flush
    if TiDBService.is_configured():
        try:
            fresh_rows = [s for s in shipments if not s.get("sync_date")]
            if fresh_rows:
                eff_mod = task_mod if task_mod in ("sale", "return") else "sale"
                eff_date = await asyncio.to_thread(TiDBService.upsert_batch_initial, task_id, eff_mod, fresh_rows)
                for s in fresh_rows:
                    s["sync_date"] = eff_date
                    s["batch_id"] = task_id
                try:
                    c_upd = sqlite3.connect(DB_PATH, timeout=30.0)
                    c_upd.execute("UPDATE shipments SET batch_id = COALESCE(NULLIF(batch_id, ''), ?), sync_date = ? WHERE task_id = ? AND (sync_date IS NULL OR sync_date = '')", (task_id, eff_date, task_id))
                    c_upd.commit()
                    c_upd.close()
                except Exception:
                    pass
        except Exception as tidb_init_err:
            print(f"[TiDB] Initial batch upsert warning: {tidb_init_err}")

    tidb_flush_buffer: List[dict] = []
    tidb_flush_lock = asyncio.Lock()

    async def flush_tidb_buffer(force: bool = False):
        if not TiDBService.is_configured():
            return
        async with tidb_flush_lock:
            if not tidb_flush_buffer:
                return
            if not force and len(tidb_flush_buffer) < 25:
                return
            to_send = list(tidb_flush_buffer)
            tidb_flush_buffer.clear()
        try:
            await asyncio.to_thread(TiDBService.update_shipments_batch, task_id, to_send)
        except Exception as tidb_err:
            print(f"[TiDB] Batch update warning: {tidb_err}")

    # We define progress callback to update SQLite task
    async def progress_callback(progress, current_action, log_message, log_level, shipment=None, record_api: bool = False, skip_shipments_update: bool = False, shipments_batch=None):
        batch_items = shipments_batch if shipments_batch else ([shipment] if shipment else [])
        if batch_items:
            if task_id not in task_delta_updates:
                task_delta_updates[task_id] = []
            for item in batch_items:
                task_delta_updates[task_id].append({
                    "tracking_number": item.get("tracking_number"),
                    "courier": item.get("courier"),
                    "status": item.get("status"),
                    "last_location": item.get("last_location"),
                    "timestamp": item.get("timestamp"),
                    "last_sync": item.get("last_sync", "-"),
                    "screenshot": item.get("screenshot", "-")
                })
            if TiDBService.is_configured():
                async with tidb_flush_lock:
                    tidb_flush_buffer.extend(batch_items)

        for db_attempt in range(3):
            conn = None
            try:
                conn = sqlite3.connect(DB_PATH, timeout=30.0)
                conn.execute("PRAGMA busy_timeout = 30000;")
                cursor = conn.cursor()
                cursor.execute("UPDATE tasks SET progress = ?, current_action = ? WHERE task_id = ?", (progress, current_action, task_id))
                if record_api:
                    cursor.execute("INSERT INTO api_usage DEFAULT VALUES;")

                if batch_items:
                    cursor.executemany("""
                    UPDATE shipments 
                    SET status = ?, last_location = ?, timestamp = ?, last_sync = ?, screenshot = ?, raw_data = ? 
                    WHERE task_id = ? AND tracking_number = ?
                    """, [
                        (s["status"], s["last_location"], s["timestamp"], s.get("last_sync", "-"), s.get("screenshot", "-"), json.dumps(s.get("events", [])), task_id, s["tracking_number"])
                        for s in batch_items
                    ])
                elif not skip_shipments_update:
                    cursor.executemany("""
                    UPDATE shipments 
                    SET status = ?, last_location = ?, timestamp = ?, last_sync = ?, screenshot = ?, raw_data = ? 
                    WHERE task_id = ? AND tracking_number = ?
                    """, [
                        (s["status"], s["last_location"], s["timestamp"], s.get("last_sync", "-"), s.get("screenshot", "-"), json.dumps(s.get("events", [])), task_id, s["tracking_number"])
                        for s in shipments_to_track
                    ])

                cursor.execute("INSERT INTO logs (task_id, message, level) VALUES (?, ?, ?)", (task_id, log_message, log_level))
                conn.commit()
                conn.close()
                break
            except sqlite3.OperationalError as db_lock_err:
                if conn:
                    try:
                        conn.close()
                    except Exception:
                        pass
                if "locked" in str(db_lock_err).lower() and db_attempt < 2:
                    await asyncio.sleep(0.15 * (db_attempt + 1))
                    continue
                print("progress_callback DB error:", db_lock_err)
                break
            except Exception as db_err:
                if conn:
                    try:
                        conn.close()
                    except Exception:
                        pass
                print("progress_callback DB error:", db_err)
                break

        await flush_tidb_buffer(force=bool(skip_shipments_update))

    try:
        run_state = await TrackingService.track_shipments(
            shipments_to_track,
            task_id,
            progress_callback,
            capture_screenshot=capture_screenshot,
            completed_offset=completed_offset,
            grand_total=grand_total
        )
        await flush_tidb_buffer(force=True)
        conn = sqlite3.connect(DB_PATH, timeout=30.0)
        if run_state == "paused":
            conn.execute("UPDATE tasks SET status = ? WHERE task_id = ?", ("paused", task_id))
        else:
            conn.execute("UPDATE tasks SET status = ?, progress = 100, current_action = ? WHERE task_id = ?", ("completed", "Tracking completed successfully", task_id))
        conn.commit()
        conn.close()
    except asyncio.CancelledError:
        await flush_tidb_buffer(force=True)
        print(f"[*] Task {task_id} was cancelled by user delete/clear. Releasing all worker slots immediately.")
        try:
            conn = sqlite3.connect(DB_PATH, timeout=30.0)
            conn.execute("UPDATE tasks SET status = ?, current_action = ? WHERE task_id = ?", ("cancelled", "Tracking cancelled by user", task_id))
            conn.commit()
            conn.close()
        except Exception:
            pass
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        conn = sqlite3.connect(DB_PATH, timeout=30.0)
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET status = ?, progress = 100, current_action = ? WHERE task_id = ?", ("failed", f"Failed: {str(e)}", task_id))
        cursor.execute("INSERT INTO logs (task_id, message, level) VALUES (?, ?, ?)", (task_id, f"Fatal tracking engine error: {str(e)}", "error"))
        conn.commit()
        conn.close()
    finally:
        active_running_tasks.pop(task_id, None)
        task_module_map.pop(task_id, None)


class QuerySingleRequest(BaseModel):
    tracking_number: str
    courier: str
    capture_screenshot: Optional[bool] = False
    module: Optional[str] = "sale"

@app.post('/api/track/query_single')
async def query_single_shipment(body: QuerySingleRequest):
    awb = body.tracking_number.strip()
    courier = body.courier.strip()
    capture_screenshot = body.capture_screenshot or False
    
    if not awb or not courier:
        raise HTTPException(status_code=400, detail="AWB number and Courier are required")
        
    scraper = ScraperFactory.get_scraper(courier, awb=awb)
    if not scraper:
        raise HTTPException(status_code=400, detail=f"Courier '{courier}' not supported")
        
    req_payload = {
        "tracking_number": awb,
        "courier": courier,
        "capture_screenshot": capture_screenshot
    }
    print(f"\n========================================================")
    print(f"[SINGLE QUERY REQUEST] >>> Courier: {courier} | AWB: {awb}")
    print(f"[SINGLE QUERY REQUEST] JSON: {json.dumps(req_payload)}")
    print(f"--------------------------------------------------------")

    # Track immediately
    try:
        result = await scraper.track(awb, capture_screenshot=capture_screenshot)
        print(f"[SINGLE QUERY RESPONSE] <<< Courier: {courier} | AWB: {awb}")
        print(f"[SINGLE QUERY RESPONSE] JSON Result:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        print(f"========================================================\n")
        status = result["status"]
        last_location = result["last_location"]
        timestamp = result["timestamp"]
        screenshot = result.get("screenshot", "-")
        events = result.get("events", [])
    except Exception as e:
        print(f"[SINGLE QUERY ERROR] <<< Courier: {courier} | AWB: {awb} | Error: {e}")
        status = "Scrape Error"
        last_location = f"Error: {str(e)}"
        timestamp = "-"
        screenshot = "-"
        events = []
    finally:
        if capture_screenshot:
            try:
                from browser.playwright_manager import playwright_manager
                await playwright_manager.close_browser()
            except Exception:
                pass
        
    # API calls tracking
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO api_usage DEFAULT VALUES;")
    cursor.execute("SELECT COUNT(*) FROM api_usage WHERE timestamp >= datetime('now', 'start of day');")
    today_api_calls = cursor.fetchone()[0]
    conn.commit()
    conn.close()

    if TiDBService.is_configured():
        try:
            from datetime import datetime
            today_str = get_ist_today().isoformat()
            q_batch_id = f"quick_{today_str}"
            q_mod = (body.module or "sale").strip().lower()
            if q_mod not in ("sale", "return"):
                q_mod = "sale"
            q_item = {
                "tracking_number": awb,
                "courier": courier,
                "status": status,
                "last_location": last_location,
                "timestamp": timestamp,
                "last_sync": datetime.now().strftime("%d-%m-%Y %I:%M:%S %p"),
                "screenshot": screenshot,
                "events": events,
            }
            await asyncio.to_thread(TiDBService.upsert_batch_initial, q_batch_id, q_mod, [q_item], today_str)
        except Exception as _q_err:
            print(f"[TiDB] Quick track save warning: {_q_err}")
    
    return {
        "tracking_number": awb,
        "courier": courier,
        "status": status,
        "last_location": last_location,
        "timestamp": timestamp,
        "screenshot": screenshot,
        "events": events,
        "api_calls": today_api_calls
    }




@app.post('/api/track/start')
async def start_tracking(body: StartTrackRequest, background_tasks: BackgroundTasks):
    task_id = body.task_id
    capture_screenshot = body.capture_screenshot or False
    selected_tracking_numbers = [str(x).strip() for x in body.selected_tracking_numbers if x and str(x).strip()] if body.selected_tracking_numbers else None
    if selected_tracking_numbers and len(selected_tracking_numbers) == 0:
        selected_tracking_numbers = None

    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM tasks WHERE task_id = ?", (task_id,))
    exists = cursor.fetchone()

    # Synchronize shipments into DB if body.shipments provided
    if body.shipments:
        cursor.execute("SELECT tracking_number FROM shipments WHERE task_id = ?", (task_id,))
        existing_awbs = set(r[0] for r in cursor.fetchall())
        new_rows_sql = []
        for s in body.shipments:
            raw_awb = s.get("tracking_number")
            if raw_awb:
                awb = clean_tracking_number(raw_awb)
                if awb and awb not in existing_awbs:
                    new_rows_sql.append((
                        task_id,
                        s.get("channel", ""),
                        s.get("seller_name", ""),
                        s.get("return_date", ""),
                        s.get("return_id", ""),
                        s.get("mp_date", ""),
                        s.get("days_left", ""),
                        s.get("invoice_no", ""),
                        s.get("order_id", ""),
                        s.get("item_sku", ""),
                        s.get("amt", ""),
                        awb,
                        s.get("courier", "Delhivery"),
                        s.get("platform_status", ""),
                        s.get("status", "Pending"),
                        s.get("last_location", "Awaiting scan"),
                        s.get("timestamp", "-"),
                        s.get("last_sync", "-"),
                        s.get("screenshot", "-"),
                        json.dumps(s.get("events", [])),
                        s.get("batch_id", "") or task_id,
                        s.get("sync_date", "") or ""
                    ))
                    existing_awbs.add(awb)
        if new_rows_sql:
            cursor.executemany("""
            INSERT INTO shipments (task_id, channel, seller_name, return_date, return_id, mp_date, days_left, invoice_no, order_id, item_sku, amt, tracking_number, courier, platform_status, status, last_location, timestamp, last_sync, screenshot, raw_data, batch_id, sync_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, new_rows_sql)
    elif not exists:
        conn.close()
        raise HTTPException(status_code=404, detail="Task ID not found")

    is_resume = bool(body.is_resume)
    num_to_track = len(selected_tracking_numbers) if selected_tracking_numbers else (len(body.shipments) if body.shipments else 0)
    action_msg = f"Resuming sync for {num_to_track} remaining shipments..." if is_resume else (f"Starting sync for {num_to_track} shipments..." if num_to_track > 0 else "Starting sync...")

    req_mod = (body.module or "").strip().lower()
    if req_mod not in ("sale", "return"):
        req_mod = None
    if is_resume:
        cursor.execute("""
        INSERT INTO tasks (task_id, module, status, progress, current_action)
        VALUES (?, COALESCE(?, 'sale'), 'running', 0, ?)
        ON CONFLICT(task_id) DO UPDATE SET
            status = 'running',
            module = COALESCE(?, tasks.module),
            current_action = ?
        """, (task_id, req_mod, action_msg, req_mod, action_msg))
    else:
        cursor.execute("""
        INSERT INTO tasks (task_id, module, status, progress, current_action)
        VALUES (?, COALESCE(?, 'sale'), 'running', 0, ?)
        ON CONFLICT(task_id) DO UPDATE SET
            status = 'running',
            module = COALESCE(?, tasks.module),
            progress = 0,
            current_action = ?
        """, (task_id, req_mod, action_msg, req_mod, action_msg))
    
    cursor.execute("DELETE FROM logs WHERE task_id = ?", (task_id,))
    cursor.execute("INSERT INTO logs (task_id, message, level) VALUES (?, ?, ?)", (task_id, action_msg, "info"))
    # Look up module for task_id to enable scoped cancellation
    cursor.execute("SELECT module FROM tasks WHERE task_id = ?", (task_id,))
    row_m = cursor.fetchone()
    mod = (row_m[0] if row_m and row_m[0] else "general").lower()
    task_module_map[task_id] = mod
    conn.commit()
    conn.close()

    # Cancel any previous task for the same task_id if still active
    if task_id in active_running_tasks:
        prev_t = active_running_tasks[task_id]
        if not prev_t.done():
            prev_t.cancel()

    # Launch as managed asyncio Task
    bg_task = asyncio.create_task(
        run_tracking_simulation(
            task_id,
            capture_screenshot,
            selected_tracking_numbers,
            is_resume=is_resume,
            req_completed_offset=body.completed_offset,
            req_grand_total=body.grand_total
        )
    )
    active_running_tasks[task_id] = bg_task

    return {"status": "started"}


@app.post('/api/track/stop')
async def stop_tracking(body: StopTrackingRequest):
    """Gracefully pause background tracking after in-flight shipments finish."""
    TrackingService.request_stop(body.task_id)
    try:
        conn = sqlite3.connect(DB_PATH, timeout=30.0)
        conn.execute("UPDATE tasks SET current_action = ? WHERE task_id = ? AND status = 'running'", ("Stopping after current sync...", body.task_id))
        conn.commit()
        conn.close()
    except Exception:
        pass
    return {"status": "stopping", "task_id": body.task_id}


@app.post('/api/track/sync_single')
async def sync_single_shipment(body: SyncSingleRequest):
    from services.tracking_service import is_return_id_only
    task_id = body.task_id
    awb = body.tracking_number
    courier = body.courier
    capture_screenshot = body.capture_screenshot or False

    if is_return_id_only(awb, body.return_id or ""):
        result = {
            "status": "Return ID Only (No AWB)",
            "last_location": "No courier AWB generated",
            "timestamp": "-",
            "screenshot": "-",
            "events": []
        }
    else:
        scraper = ScraperFactory.get_scraper(courier, awb=awb)
        if not scraper:
            raise HTTPException(status_code=400, detail=f"Courier '{courier}' not supported")

        req_payload = {
            "tracking_number": awb,
            "courier": courier,
            "task_id": task_id,
            "capture_screenshot": capture_screenshot
        }
        print(f"\n========================================================")
        print(f"[SINGLE SYNC REQUEST] >>> Courier: {courier} | AWB: {awb}")
        print(f"[SINGLE SYNC REQUEST] JSON: {json.dumps(req_payload)}")
        print(f"--------------------------------------------------------")

    try:
        if not is_return_id_only(awb, body.return_id or ""):
            result = await scraper.track(awb, capture_screenshot=capture_screenshot)
            print(f"[SINGLE SYNC RESPONSE] <<< Courier: {courier} | AWB: {awb}")
            print(f"[SINGLE SYNC RESPONSE] JSON Result:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            print(f"========================================================\n")
        
        from datetime import datetime
        last_sync_str = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
        
        # Self-healing: Ensure task and shipment exist in DB
        conn = sqlite3.connect(DB_PATH, timeout=30.0)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO api_usage DEFAULT VALUES;")
        cursor.execute("INSERT OR IGNORE INTO tasks (task_id, status, progress, current_action) VALUES (?, ?, ?, ?)", (task_id, "idle", 0, "Idle"))
        
        events = result.get("events", [])
        events_json = json.dumps(events)
        
        cursor.execute("SELECT screenshot FROM shipments WHERE task_id = ? AND tracking_number = ?", (task_id, awb))
        existing_shipment = cursor.fetchone()
        
        final_screenshot = result.get("screenshot", "-")
        if (not final_screenshot or final_screenshot == "-") and existing_shipment and existing_shipment[0] and existing_shipment[0] != "-":
            final_screenshot = existing_shipment[0]
            
        if not existing_shipment:
            cursor.execute("""
            INSERT INTO shipments (task_id, channel, seller_name, return_date, return_id, mp_date, days_left, invoice_no, order_id, item_sku, amt, tracking_number, courier, platform_status, status, last_location, timestamp, last_sync, screenshot, raw_data)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                task_id,
                body.channel or "",
                body.seller_name or "",
                body.return_date or "",
                body.return_id or "",
                body.mp_date or "",
                body.days_left or "",
                body.invoice_no or "",
                body.order_id or "",
                body.item_sku or "",
                body.amt or "",
                awb,
                courier,
                body.platform_status or "",
                result.get("status"),
                result.get("last_location"),
                result.get("timestamp"),
                last_sync_str,
                final_screenshot,
                events_json
            ))
        else:
            cursor.execute("""
            UPDATE shipments 
            SET status = ?, last_location = ?, timestamp = ?, last_sync = ?, screenshot = ?, raw_data = ? 
            WHERE task_id = ? AND tracking_number = ?
            """, (result.get("status"), result.get("last_location"), result.get("timestamp"), last_sync_str, final_screenshot, events_json, task_id, awb))
        
        # Log the manual update
        cursor.execute("""
        INSERT INTO logs (task_id, message, level) 
        VALUES (?, ?, ?)
        """, (task_id, f"Manually synced {courier} AWB {awb}. Status: {result.get('status')}", "success"))
        
        # Get today's API calls count
        cursor.execute("SELECT COUNT(*) FROM api_usage WHERE timestamp >= datetime('now', 'start of day');")
        today_api_calls = cursor.fetchone()[0]

        conn.commit()
        conn.close()

        if TiDBService.is_configured():
            try:
                eff_bid = (body.batch_id or "").strip() or task_id
                eff_mod = (body.module or "").strip().lower()
                if eff_mod not in ("sale", "return"):
                    eff_mod = "sale"
                single_row = {
                    "batch_id": eff_bid,
                    "channel": body.channel or "",
                    "seller_name": body.seller_name or "",
                    "return_date": body.return_date or "",
                    "return_id": body.return_id or "",
                    "mp_date": body.mp_date or "",
                    "days_left": body.days_left or "",
                    "invoice_no": body.invoice_no or "",
                    "order_id": body.order_id or "",
                    "item_sku": body.item_sku or "",
                    "amt": body.amt or "",
                    "tracking_number": awb,
                    "courier": courier,
                    "platform_status": body.platform_status or "",
                    "status": result.get("status"),
                    "last_location": result.get("last_location"),
                    "timestamp": result.get("timestamp"),
                    "last_sync": last_sync_str,
                    "screenshot": final_screenshot,
                    "events": events,
                }
                updated_rows = await asyncio.to_thread(TiDBService.update_shipments_batch, eff_bid, [single_row])
                if not updated_rows:
                    await asyncio.to_thread(TiDBService.upsert_batch_initial, eff_bid, eff_mod, [single_row])
            except Exception as _s_err:
                print(f"[TiDB] Single sync update warning: {_s_err}")
        
        return {
            "status": result.get("status"),
            "last_location": result.get("last_location"),
            "timestamp": result.get("timestamp"),
            "last_sync": last_sync_str,
            "screenshot": final_screenshot,
            "events": events,
            "api_calls": today_api_calls
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scrape error: {str(e)}")


@app.get('/api/track/events/{awb}')
async def get_shipment_events(awb: str, db_id: Optional[int] = None):
    clean_awb = awb.strip()
    if db_id is not None and TiDBService.is_configured():
        try:
            tidb_ev = await asyncio.to_thread(TiDBService.get_row_events, db_id, None)
            if tidb_ev:
                return tidb_ev
        except Exception:
            pass

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT raw_data, courier, status, last_location, timestamp, screenshot FROM shipments WHERE tracking_number = ? ORDER BY id DESC LIMIT 1", (clean_awb,))
    row = cursor.fetchone()
    conn.close()
    
    events = []
    if row and row[0]:
        try:
            events = json.loads(row[0])
        except Exception:
            events = []

    if (not row or not events) and TiDBService.is_configured():
        try:
            tidb_ev = await asyncio.to_thread(TiDBService.get_row_events, None, clean_awb)
            if tidb_ev:
                return tidb_ev
        except Exception:
            pass

    return {
        "tracking_number": clean_awb,
        "courier": row[1] if row else "",
        "status": row[2] if row else "Pending",
        "last_location": row[3] if row else "",
        "timestamp": row[4] if row else "-",
        "screenshot": row[5] if row else "-",
        "events": events
    }


@app.get('/api/track/progress')
async def get_progress(task_id: str, delta: bool = False):
    conn = sqlite3.connect(DB_PATH, timeout=20.0)
    cursor = conn.cursor()
    cursor.execute("SELECT status, progress, current_action FROM tasks WHERE task_id = ?", (task_id,))
    task_row = cursor.fetchone()
    if not task_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Task ID not found")
        
    status, progress, current_action = task_row
    
    # Get logs
    cursor.execute("SELECT message, level FROM logs WHERE task_id = ? ORDER BY id ASC", (task_id,))
    log_rows = cursor.fetchall()
    logs = [{"message": r[0], "level": r[1]} for r in log_rows]
    cursor.execute("DELETE FROM logs WHERE task_id = ?", (task_id,))
    
    # Get today's API calls count
    cursor.execute("SELECT COUNT(*) FROM api_usage WHERE timestamp >= datetime('now', 'start of day');")
    today_api_calls = cursor.fetchone()[0]

    # ULTRA-LOW BANDWIDTH DELTA POLLING
    # When delta=True and task is still running, avoid serializing thousands of rows on every 2-3 seconds!
    if delta and status not in ("completed", "failed", "paused"):
        cursor.execute("SELECT COUNT(*) FROM shipments WHERE task_id = ?", (task_id,))
        total_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM shipments WHERE task_id = ? AND LOWER(status) = 'delivered'", (task_id,))
        delivered = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM shipments WHERE task_id = ? AND LOWER(status) IN ('in transit', 'out for delivery', 'picked up', 'out for pickup')", (task_id,))
        transit = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM shipments WHERE task_id = ? AND (LOWER(status) LIKE '%fail%' OR LOWER(status) LIKE '%invalid%' OR LOWER(status) LIKE '%error%')", (task_id,))
        failed = cursor.fetchone()[0]
        conn.commit()
        conn.close()

        stats = {
            "total": total_count,
            "delivered": delivered,
            "transit": transit,
            "failed": failed,
            "api_calls": today_api_calls
        }

        # Drain delta buffer
        updates = task_delta_updates.pop(task_id, [])

        return {
            "status": status,
            "progress": progress,
            "current_action": current_action,
            "stats": stats,
            "logs": logs,
            "is_delta": True,
            "updates": updates,
            "shipments": []  # Zero data waste!
        }
    
    # Get full shipments (when completed, failed, or standard poll)
    cursor.execute("SELECT channel, seller_name, return_date, return_id, mp_date, days_left, invoice_no, order_id, item_sku, amt, tracking_number, courier, platform_status, status, last_location, timestamp, last_sync, screenshot FROM shipments WHERE task_id = ?", (task_id,))
    shipment_rows = cursor.fetchall()
    shipments = []
    for r in shipment_rows:
        shipments.append({
            "channel": r[0] or "",
            "seller_name": r[1] or "",
            "return_date": r[2] or "",
            "return_id": r[3] or "",
            "mp_date": r[4] or "",
            "days_left": r[5] or "",
            "invoice_no": r[6] or "",
            "order_id": r[7] or "",
            "item_sku": r[8] or "",
            "amt": r[9] or "",
            "tracking_number": r[10],
            "courier": r[11],
            "platform_status": r[12] or "",
            "status": r[13],
            "last_location": r[14],
            "timestamp": r[15],
            "last_sync": r[16] or "-",
            "screenshot": r[17] or "-"
        })
        
    conn.commit()
    conn.close()
    
    # Calculate stats
    delivered = sum(1 for s in shipments if s["status"].lower() == "delivered")
    transit = sum(1 for s in shipments if s["status"].lower() in ["in transit", "out for delivery", "picked up", "out for pickup"])
    failed = sum(1 for s in shipments if "failed" in s["status"].lower() or "invalid" in s["status"].lower() or "error" in s["status"].lower())
    
    stats = {
        "total": len(shipments),
        "delivered": delivered,
        "transit": transit,
        "failed": failed,
        "api_calls": today_api_calls
    }
    
    task_delta_updates.pop(task_id, None)

    return {
        "status": status,
        "progress": progress,
        "current_action": current_action,
        "shipments": shipments,
        "is_delta": False,
        "updates": [],
        "stats": stats,
        "logs": logs
    }


def generate_excel_stream(shipment_rows, task_id: str, request: Request):
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill
    from openpyxl.utils import get_column_letter

    has_pillow = False
    OpenpyxlImage = None
    try:
        from PIL import Image as PILImage
        from openpyxl.drawing.image import Image as OpenpyxlImage
        has_pillow = True
    except Exception as e:
        print(f"[EXCEL EXPORT] Pillow/OpenpyxlImage not available ({e}). Falling back to text links.")
        has_pillow = False

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Tracking Results"

    # Define headers matching the Excel layout followed by tracking status and trailing blank columns
    headers = [
        "Channel", "Seller Name", "Return Date", "Return Id", "MP Date", "Days Left",
        "Invoice No.", "Order id", "Item SKU", "Amt", "AWB No.", "Courier Partner", "Platform Status",
        "Status", "Last Location", "Timestamp", "Last Sync", "Image",
        "Ticket no", "Dispute Reason", "Ticket Status", "Remark"
    ]
    ws.append(headers)
    ws.row_dimensions[1].height = 26

    # Set Header styling (bold, light gray background, center align)
    header_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    header_font = Font(name="Segoe UI", size=11, bold=True, color="334155")
    header_align = Alignment(horizontal="center", vertical="center")

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_align

    # Add data rows with colors matching the frontend palette
    AWB_COLORS_HEX = [
        '1E40AF', '9D174D', '065F46', '92400E', '5B21B6',
        'C2410C', '155E75', '9F1239', '166534', '3730A3',
        '854D0E', '6B21A8', '134E4A', '991B1B', '075985',
        '86198F', '3F6212', '334155', 'BE123C', '115E59',
        'A21CAF', '14532D', '1E3A8A', '78350F', '831843',
        '4C1D95', '064E3B', '9A3412', '0F172A', '713F12'
    ]

    blue_icon_path = os.path.join(STATIC_DIR, "gallery_icon_blue_excel.png")
    red_icon_path = os.path.join(STATIC_DIR, "gallery_icon_red_excel.png")

    for idx, r in enumerate(shipment_rows):
        row_num = idx + 2
        ws.row_dimensions[row_num].height = 24
        row_color = AWB_COLORS_HEX[idx % len(AWB_COLORS_HEX)]
        row_font = Font(name="Segoe UI", size=11, color=row_color)
        
        # Write values (columns 1 to 17)
        values = [
            r[0] or "",   # 1: Channel
            r[1] or "",   # 2: Seller Name
            r[2] or "",   # 3: Return Date
            r[3] or "",   # 4: Return Id
            r[4] or "",   # 5: MP Date
            r[5] or "",   # 6: Days Left
            r[6] or "",   # 7: Invoice No.
            r[7] or "",   # 8: Order id
            r[8] or "",   # 9: Item SKU
            r[9] or "",   # 10: Amt
            r[10] or "",  # 11: AWB No.
            r[11] or "",  # 12: Courier Partner
            r[12] or "",  # 13: Platform Status
            r[13] or "",  # 14: Status
            r[14] or "",  # 15: Last Location
            r[15] or "",  # 16: Timestamp
            r[16] or "-"  # 17: Last Sync
        ]
        
        for col_idx, val in enumerate(values, start=1):
            cell = ws.cell(row=row_num, column=col_idx, value=val)
            cell.font = row_font
            # Alignments: Left align for text/location/seller, Center for status/numbers/dates
            if col_idx in [1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 16, 17]:
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")
                
        # Write Image icon / hyperlink column (col_idx = 18 / Column R)
        screenshot_path = r[17] if len(r) > 17 else "-"
        awb_for_link = r[10] or ""     # tracking_number
        courier_for_link = r[11] or "" # courier
        cell = ws.cell(row=row_num, column=18)
        cell.alignment = Alignment(horizontal="center", vertical="center")

        if screenshot_path and screenshot_path != "-":
            # Build screenshot URL
            base_url_str = str(request.base_url).rstrip('/')
            if str(screenshot_path).startswith("http"):
                link_url = screenshot_path
            else:
                link_url = f"{base_url_str}{screenshot_path}"

            # Only gallery emoji, no text — clicking opens screenshot/tracking page
            cell.value = "🖼️"
            cell.hyperlink = link_url
            cell.font = Font(name="Segoe UI", size=14, color="1155CC", underline="single", bold=True)
        else:
            # No screenshot — show direct courier tracking link with just gallery icon
            direct_url = get_courier_direct_url(courier_for_link, awb_for_link)
            cell.value = "🖼️"
            cell.hyperlink = direct_url
            cell.font = Font(name="Segoe UI", size=14, color="CC4400", underline="single")

        # Trailing blank columns (19: Ticket no, 20: Dispute Reason, 21: Ticket Status, 22: Remark) — keep cells empty
        for blank_col_idx in (19, 20, 21, 22):
            blank_cell = ws.cell(row=row_num, column=blank_col_idx, value="")
            blank_cell.font = row_font
            blank_cell.alignment = Alignment(horizontal="left", vertical="center")

    # Auto-adjust column widths
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        if col_letter == 'R':
            ws.column_dimensions['R'].width = 14
            continue
        max_len = 0
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

    # Save to dynamic buffer
    out_buf = io.BytesIO()
    wb.save(out_buf)
    out_buf.seek(0)

    filename_suffix = (task_id[:8] if task_id else "export")
    return StreamingResponse(
        out_buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=tracking_export_{filename_suffix}.xlsx"}
    )


@app.get('/api/export')
async def export_results(task_id: str, request: Request):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT channel, seller_name, return_date, return_id, mp_date, days_left, invoice_no, order_id, item_sku, amt, tracking_number, courier, platform_status, status, last_location, timestamp, last_sync, screenshot FROM shipments WHERE task_id = ?", (task_id,))
    shipment_rows = cursor.fetchall()
    conn.close()
    
    if not shipment_rows:
        raise HTTPException(status_code=404, detail="Task ID not found")
        
    return generate_excel_stream(shipment_rows, task_id, request)


@app.post('/api/export_direct')
async def export_direct(body: ExportDirectRequest, request: Request):
    """Export Excel directly from client-supplied shipments if server DB was reset."""
    rows = []
    for s in body.shipments:
        rows.append((
            s.get("channel", ""),
            s.get("seller_name", ""),
            s.get("return_date", ""),
            s.get("return_id", ""),
            s.get("mp_date", ""),
            s.get("days_left", ""),
            s.get("invoice_no", ""),
            s.get("order_id", ""),
            s.get("item_sku", ""),
            s.get("amt", ""),
            s.get("tracking_number", ""),
            s.get("courier", ""),
            s.get("platform_status", ""),
            s.get("status", ""),
            s.get("last_location", ""),
            s.get("timestamp", ""),
            s.get("last_sync", "-"),
            s.get("screenshot", "-")
        ))
    return generate_excel_stream(rows, body.task_id or "export", request)


@app.post('/api/download-screenshots')
async def download_screenshots(body: DownloadScreenshotsRequest):
    tracking_numbers = [str(x).strip() for x in (body.tracking_numbers or []) if str(x).strip()]
    task_id = (body.task_id or "").strip()

    target_screenshots = []
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    if tracking_numbers:
        placeholders = ','.join('?' for _ in tracking_numbers)
        cursor.execute(f"SELECT tracking_number, courier, screenshot FROM shipments WHERE tracking_number IN ({placeholders})", tracking_numbers)
        rows = cursor.fetchall()
        for r in rows:
            if r[2] and r[2] != '-':
                target_screenshots.append((r[0], r[1], r[2]))
    elif task_id:
        cursor.execute("SELECT tracking_number, courier, screenshot FROM shipments WHERE task_id = ?", (task_id,))
        rows = cursor.fetchall()
        for r in rows:
            if r[2] and r[2] != '-':
                target_screenshots.append((r[0], r[1], r[2]))
    else:
        cursor.execute("SELECT tracking_number, courier, screenshot FROM shipments WHERE screenshot IS NOT NULL AND screenshot != '-'")
        rows = cursor.fetchall()
        for r in rows:
            target_screenshots.append((r[0], r[1], r[2]))
    conn.close()

    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
    zip_buffer = io.BytesIO()
    found_count = 0
    
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        added_awbs = set()
        
        # 1. From database records (Google Drive URL or local path)
        for awb, courier, sc_path in target_screenshots:
            if awb in added_awbs:
                continue
            if str(sc_path).startswith("http"):
                try:
                    if "/file/d/" in str(sc_path):
                        file_id = str(sc_path).split("/file/d/")[1].split("/")[0]
                        cdn_url = f"https://lh3.googleusercontent.com/d/{file_id}"
                        import urllib.request
                        req = urllib.request.Request(cdn_url, headers={"User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(req, timeout=12) as resp:
                            img_bytes = resp.read()
                            zip_filename = f"{awb}_{courier}.jpg"
                            zip_file.writestr(zip_filename, img_bytes)
                            added_awbs.add(awb)
                            found_count += 1
                except Exception as dl_err:
                    print(f"[DownloadScreenshots] Error downloading {awb} from Drive: {dl_err}")
            else:
                filename = os.path.basename(sc_path)
                disk_path = os.path.join(SCREENSHOTS_DIR, filename)
                if os.path.exists(disk_path):
                    zip_file.write(disk_path, arcname=filename)
                    added_awbs.add(awb)
                    found_count += 1
                
        # 2. Disk fallback: Only select files with courier name ({awb}_{courier}.png)
        all_disk_files = [f for f in os.listdir(SCREENSHOTS_DIR) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))]
        
        candidate_awbs = tracking_numbers if tracking_numbers else [
            f.split('_')[0] for f in all_disk_files 
            if '_' in f and not f.startswith(('test_', 'delhivery_'))
        ]
        
        for awb in candidate_awbs:
            if awb in added_awbs:
                continue
            # Look for file starting with {awb}_ (contains courier name)
            matching = [f for f in all_disk_files if f.startswith(f"{awb}_")]
            if matching:
                chosen = matching[0]
                disk_path = os.path.join(SCREENSHOTS_DIR, chosen)
                if os.path.isfile(disk_path):
                    zip_file.write(disk_path, arcname=chosen)
                    added_awbs.add(awb)
                    found_count += 1

    if found_count == 0:
        raise HTTPException(status_code=404, detail="No screenshots found. Please sync with Screenshot Mode first.")

    zip_buffer.seek(0)
    now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    headers = {
        "Content-Disposition": f"attachment; filename=screenshots_{now_str}.zip"
    }
    return StreamingResponse(zip_buffer, media_type="application/zip", headers=headers)



@app.post('/api/restore_task')
async def restore_task(body: RestoreTaskRequest):
    """Restore task and shipments into SQLite database from client session storage."""
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    cursor = conn.cursor()
    
    # Check if task already exists and is actively running
    cursor.execute("SELECT status, progress FROM tasks WHERE task_id = ?", (body.task_id,))
    existing_task = cursor.fetchone()
    if existing_task and existing_task[0] == "running":
        conn.close()
        return {"status": "already_running", "count": len(body.shipments)}

    # Calculate actual status and progress based on shipments
    total = len(body.shipments)
    pending_count = sum(1 for s in body.shipments if s.get("status", "").lower() in ["pending", "", "retry needed (rate limit)", "scrape error", "scrape failed"] or s.get("last_location", "") in ["Awaiting scan", "Pending scan"] or not s.get("last_sync") or s.get("last_sync") == "-")
    completed_count = total - pending_count
    actual_progress = int((completed_count / total) * 100) if total > 0 else 0
    task_status = "completed" if (pending_count == 0 and total > 0) else "idle"
    action_text = "All shipments synced" if task_status == "completed" else f"{completed_count}/{total} synced, {pending_count} awaiting scan"

    module = getattr(body, "module", None) or "general"
    cursor.execute("INSERT OR REPLACE INTO tasks (task_id, status, progress, current_action, module) VALUES (?, ?, ?, ?, ?)", (body.task_id, task_status, actual_progress, action_text, module))
    cursor.execute("DELETE FROM shipments WHERE task_id = ?", (body.task_id,))
    for s in body.shipments:
        cursor.execute("""
        INSERT INTO shipments (task_id, channel, seller_name, return_date, return_id, mp_date, days_left, invoice_no, order_id, item_sku, amt, tracking_number, courier, platform_status, status, last_location, timestamp, last_sync, screenshot, raw_data, module)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            body.task_id,
            s.get("channel", ""),
            s.get("seller_name", ""),
            s.get("return_date", ""),
            s.get("return_id", ""),
            s.get("mp_date", ""),
            s.get("days_left", ""),
            s.get("invoice_no", ""),
            s.get("order_id", ""),
            s.get("item_sku", ""),
            s.get("amt", ""),
            s.get("tracking_number", ""),
            s.get("courier", "Delhivery"),
            s.get("platform_status", ""),
            s.get("status", "Pending"),
            s.get("last_location", "Awaiting scan"),
            s.get("timestamp", "-"),
            s.get("last_sync", "-"),
            s.get("screenshot", "-"),
            json.dumps(s.get("events", [])),
            module
        ))
    conn.commit()
    conn.close()
    return {"status": "restored", "count": len(body.shipments)}



@app.get('/api/latest')
async def get_latest_task(module: Optional[str] = None):
    """Return the most recent task's shipments filtered by module so the UI can restore on page refresh."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    if module and module.lower() in ["sale", "return"]:
        cursor.execute("SELECT task_id, module FROM tasks WHERE LOWER(module) = LOWER(?) ORDER BY created_at DESC LIMIT 1", (module,))
    else:
        cursor.execute("SELECT task_id, module FROM tasks ORDER BY created_at DESC LIMIT 1")
    task_row = cursor.fetchone()

    if not task_row:
        conn.close()
        return {"task_id": None, "module": module or "general", "shipments": [], "stats": {"total": 0, "delivered": 0, "transit": 0, "failed": 0, "api_calls": 0}}

    task_id, task_module = task_row

    # Get shipments
    cursor.execute("SELECT channel, seller_name, return_date, return_id, mp_date, days_left, invoice_no, order_id, item_sku, amt, tracking_number, courier, platform_status, status, last_location, timestamp, last_sync, screenshot FROM shipments WHERE task_id = ?", (task_id,))
    shipment_rows = cursor.fetchall()
    shipments = []
    for r in shipment_rows:
        shipments.append({
            "channel": r[0] or "",
            "seller_name": r[1] or "",
            "return_date": r[2] or "",
            "return_id": r[3] or "",
            "mp_date": r[4] or "",
            "days_left": r[5] or "",
            "invoice_no": r[6] or "",
            "order_id": r[7] or "",
            "item_sku": r[8] or "",
            "amt": r[9] or "",
            "tracking_number": r[10],
            "courier": r[11],
            "platform_status": r[12] or "",
            "status": r[13],
            "last_location": r[14],
            "timestamp": r[15],
            "last_sync": r[16] or "-",
            "screenshot": r[17] or "-"
        })

    # Get today's API calls count
    cursor.execute("SELECT COUNT(*) FROM api_usage WHERE timestamp >= datetime('now', 'start of day');")
    today_api_calls = cursor.fetchone()[0]

    conn.close()

    # Calculate stats
    delivered = sum(1 for s in shipments if s["status"].lower() == "delivered")
    transit = sum(1 for s in shipments if s["status"].lower() in ["in transit", "out for delivery", "picked up", "out for pickup"])
    failed = sum(1 for s in shipments if "failed" in s["status"].lower() or "invalid" in s["status"].lower() or "error" in s["status"].lower())

    stats = {
        "total": len(shipments),
        "delivered": delivered,
        "transit": transit,
        "failed": failed,
        "api_calls": today_api_calls
    }

    return {"task_id": task_id, "module": task_module or "general", "shipments": shipments, "stats": stats}


@app.get('/api/task/{task_id}')
async def get_task_by_id(task_id: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT module, status, progress, current_action FROM tasks WHERE task_id = ?", (task_id,))
    t_row = cursor.fetchone()
    if not t_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")

    cursor.execute("SELECT channel, seller_name, return_date, return_id, mp_date, days_left, invoice_no, order_id, item_sku, amt, tracking_number, courier, platform_status, status, last_location, timestamp, last_sync, screenshot FROM shipments WHERE task_id = ?", (task_id,))
    shipment_rows = cursor.fetchall()
    shipments = []
    for r in shipment_rows:
        shipments.append({
            "channel": r[0] or "",
            "seller_name": r[1] or "",
            "return_date": r[2] or "",
            "return_id": r[3] or "",
            "mp_date": r[4] or "",
            "days_left": r[5] or "",
            "invoice_no": r[6] or "",
            "order_id": r[7] or "",
            "item_sku": r[8] or "",
            "amt": r[9] or "",
            "tracking_number": r[10],
            "courier": r[11],
            "platform_status": r[12] or "",
            "status": r[13],
            "last_location": r[14],
            "timestamp": r[15],
            "last_sync": r[16] or "-",
            "screenshot": r[17] or "-"
        })

    cursor.execute("SELECT COUNT(*) FROM api_usage WHERE timestamp >= datetime('now', 'start of day');")
    today_api_calls = cursor.fetchone()[0]
    conn.close()

    delivered = sum(1 for s in shipments if s["status"].lower() == "delivered")
    transit = sum(1 for s in shipments if s["status"].lower() in ["in transit", "out for delivery", "picked up", "out for pickup"])
    failed = sum(1 for s in shipments if "failed" in s["status"].lower() or "invalid" in s["status"].lower() or "error" in s["status"].lower())

    stats = {
        "total": len(shipments),
        "delivered": delivered,
        "transit": transit,
        "failed": failed,
        "api_calls": today_api_calls
    }

    return {"task_id": task_id, "module": t_row[0] or "general", "status": t_row[1], "progress": t_row[2], "shipments": shipments, "stats": stats}


@app.get('/api/admin/tasks')
async def get_admin_tasks(limit: int = 20):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT t.task_id, t.module, t.status, t.progress, t.current_action, t.created_at, COUNT(s.id) as total_shipments
    FROM tasks t
    LEFT JOIN shipments s ON t.task_id = s.task_id
    GROUP BY t.task_id
    ORDER BY t.created_at DESC
    LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    tasks = []
    for r in rows:
        tasks.append({
            "task_id": r[0],
            "module": r[1] or "general",
            "status": r[2],
            "progress": r[3],
            "current_action": r[4],
            "created_at": r[5],
            "total_shipments": r[6]
        })
    return {"tasks": tasks}


class CancelTrackingRequest(BaseModel):
    task_id: Optional[str] = None
    module: Optional[str] = None

@app.post('/api/track/cancel')
async def cancel_tracking(body: Optional[CancelTrackingRequest] = None):
    """Explicitly stop and cancel any running background tracking task."""
    target_task_id = body.task_id if body else None
    target_module = body.module if body else None
    cancelled = []
    for tid, tsk in list(active_running_tasks.items()):
        t_mod = task_module_map.get(tid, "").lower()
        if (target_task_id and tid == target_task_id) or \
           (target_module and t_mod == target_module.lower()) or \
           (not target_task_id and not target_module):
            if not tsk.done():
                print(f"[*] Cancelling background tracking task: {tid} (module: {t_mod})")
                tsk.cancel()
                cancelled.append(tid)
            active_running_tasks.pop(tid, None)
            task_module_map.pop(tid, None)
            task_delta_updates.pop(tid, None)
    return {"status": "cancelled", "tasks": cancelled}


@app.delete('/api/clear')
async def clear_all_data(module: Optional[str] = None):
    """Delete all tasks, shipments, and logs from the database (optionally by module), and cancel running background tracking tasks immediately."""
    cancelled_tasks = []
    # 1. Immediately cancel active background tasks for the specified module
    for tid, tsk in list(active_running_tasks.items()):
        mod = task_module_map.get(tid, "").lower()
        if not module or module.lower() in ["all", "general", mod]:
            if not tsk.done():
                print(f"[*] User cleared {module or 'all'} data. Cancelling active background task: {tid}")
                tsk.cancel()
                cancelled_tasks.append(tid)
            active_running_tasks.pop(tid, None)
            task_module_map.pop(tid, None)
            task_delta_updates.pop(tid, None)

    # 2. Database cleanup
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    if module and module.lower() in ["sale", "return"]:
        cursor.execute("DELETE FROM logs WHERE task_id IN (SELECT task_id FROM tasks WHERE LOWER(module) = LOWER(?))", (module,))
        cursor.execute("DELETE FROM shipments WHERE LOWER(module) = LOWER(?)", (module,))
        cursor.execute("DELETE FROM tasks WHERE LOWER(module) = LOWER(?)", (module,))
    else:
        cursor.execute("DELETE FROM logs")
        cursor.execute("DELETE FROM shipments")
        cursor.execute("DELETE FROM tasks")
    conn.commit()
    conn.close()
    return {"status": "cleared", "module": module or "all", "cancelled_tasks": cancelled_tasks}


def _get_today_api_calls() -> int:
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM api_usage WHERE timestamp >= datetime('now', 'start of day');")
        cnt = cur.fetchone()[0]
        conn.close()
        return int(cnt or 0)
    except Exception:
        return 0


@app.get('/api/history/dates')
async def history_available_dates(module: str = "all"):
    """Return IST today, default date (today or latest previous date), and all dates with saved TiDB rows."""
    if not TiDBService.is_configured():
        today_str = get_ist_today().isoformat()
        return {"today": today_str, "default_date": today_str, "dates": [], "tidb_enabled": False}
    try:
        info = await asyncio.to_thread(TiDBService.get_available_dates, module)
        info["tidb_enabled"] = True
        return info
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TiDB dates error: {str(e)}")


@app.get('/api/history/default')
async def history_default_load(
    module: str = "all",
    limit: int = 50,
    search: Optional[str] = None,
    courier: Optional[str] = None,
    status: Optional[str] = None,
):
    """
    On app open:
    - If today (IST) has data in TiDB -> load today's shipments (Page 1, 50 rows).
    - Else -> load latest previous date's shipments from TiDB (Page 1, 50 rows).
    """
    today_str = get_ist_today().isoformat()
    today_api_calls = _get_today_api_calls()
    if not TiDBService.is_configured():
        return {
            "today": today_str,
            "default_date": today_str,
            "dates": [],
            "shipments": [],
            "stats": {"total": 0, "delivered": 0, "transit": 0, "failed": 0, "api_calls": today_api_calls},
            "total_count": 0,
            "filtered_count": 0,
            "page": 1,
            "limit": limit,
            "total_pages": 1,
            "has_more": False,
            "tidb_enabled": False,
        }
    try:
        info = await asyncio.to_thread(TiDBService.get_available_dates, module)
        default_date = info.get("default_date") or today_str
        dates = info.get("dates") or []
        has_data_for_default = any(d["date"] == default_date for d in dates)
        if not has_data_for_default:
            return {
                "today": info.get("today", today_str),
                "default_date": default_date,
                "dates": dates,
                "shipments": [],
                "stats": {"total": 0, "delivered": 0, "transit": 0, "failed": 0, "api_calls": today_api_calls},
                "total_count": 0,
                "filtered_count": 0,
                "page": 1,
                "limit": limit,
                "total_pages": 1,
                "has_more": False,
                "tidb_enabled": True,
            }

        res = await asyncio.to_thread(
            TiDBService.load_shipments_by_date_range,
            default_date,
            default_date,
            module,
            0,
            limit,
            search,
            courier,
            status,
        )
        stats = res.get("stats", {"total": 0, "delivered": 0, "transit": 0, "failed": 0})
        stats["api_calls"] = today_api_calls
        return {
            "today": info.get("today", today_str),
            "default_date": default_date,
            "dates": dates,
            "shipments": res.get("shipments", []),
            "stats": stats,
            "total_count": res.get("total_count", 0),
            "filtered_count": res.get("filtered_count", 0),
            "page": res.get("page", 1),
            "limit": res.get("limit", limit),
            "total_pages": res.get("total_pages", 1),
            "has_more": res.get("has_more", False),
            "tidb_enabled": True,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TiDB default load error: {str(e)}")


@app.get('/api/history/shipments')
async def history_shipments_by_range(
    start_date: str,
    end_date: Optional[str] = None,
    module: str = "all",
    offset: int = 0,
    limit: int = 50,
    search: Optional[str] = None,
    courier: Optional[str] = None,
    status: Optional[str] = None,
):
    """Load shipments for single date or From-To range from TiDB with server-side pagination & search."""
    if not TiDBService.is_configured():
        return {
            "shipments": [],
            "stats": {"total": 0, "delivered": 0, "transit": 0, "failed": 0, "api_calls": _get_today_api_calls()},
            "total_count": 0,
            "filtered_count": 0,
            "page": 1,
            "limit": limit,
            "total_pages": 1,
            "has_more": False,
        }
    try:
        res = await asyncio.to_thread(
            TiDBService.load_shipments_by_date_range,
            start_date,
            end_date or start_date,
            module,
            offset,
            limit,
            search,
            courier,
            status,
        )
        res["stats"]["api_calls"] = _get_today_api_calls()
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TiDB range load error: {str(e)}")


@app.get('/api/history/export')
async def history_export_excel(
    request: Request,
    start_date: str,
    end_date: Optional[str] = None,
    module: str = "all",
    search: Optional[str] = None,
    courier: Optional[str] = None,
    status: Optional[str] = None,
):
    """Stream full Excel export directly from TiDB query (without loading entire dataset into browser memory)."""
    if not TiDBService.is_configured():
        raise HTTPException(status_code=400, detail="TiDB is not configured")
    try:
        e_date = end_date or start_date
        rows = await asyncio.to_thread(
            TiDBService.load_shipments_for_export,
            start_date,
            e_date,
            module,
            search,
            courier,
            status,
        )
        if not rows:
            raise HTTPException(status_code=404, detail="No shipments found for export")
        task_label = f"brandcentral_{start_date}" if start_date == e_date else f"brandcentral_{start_date}_to_{e_date}"
        return generate_excel_stream(rows, task_label, request)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"History export error: {str(e)}")


@app.get('/api/history/search')
async def history_universal_search(q: str, module: str = "all", limit: int = 200):
    """Universal AWB search across all saved dates in TiDB."""
    if not TiDBService.is_configured():
        return {"query": q, "results": [], "count": 0}
    try:
        results = await asyncio.to_thread(TiDBService.search_awb_history, q, module, limit)
        return {"query": q, "results": results, "count": len(results)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TiDB search error: {str(e)}")


@app.get('/api/history/events/{db_id}')
async def history_row_events(db_id: int):
    """On-demand timeline events lookup for any historical TiDB row."""
    if not TiDBService.is_configured():
        raise HTTPException(status_code=404, detail="TiDB not configured")
    res = await asyncio.to_thread(TiDBService.get_row_events, db_id, None)
    if not res:
        raise HTTPException(status_code=404, detail="History record not found")
    return res


@app.post('/api/db/cleanup')
@app.get('/api/db/cleanup')
async def tidb_monthly_cleanup(request: Request, secret: Optional[str] = None):
    """Secured endpoint for Google Apps Script 8:00 PM IST daily cleanup."""
    provided = (secret or request.headers.get("X-Cleanup-Secret") or "").strip()
    expected = getattr(config, "CLEANUP_SECRET", "").strip()
    if not expected or provided != expected:
        raise HTTPException(status_code=403, detail="Invalid cleanup secret")
    try:
        res = await asyncio.to_thread(TiDBService.cleanup_expired_data)
        return {"status": "ok", **res}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TiDB cleanup error: {str(e)}")


@app.get('/api/db/stats')
async def tidb_quota_and_usage(refresh: bool = False):
    """Return TiDB 50 GiB storage usage/remaining space, monthly write counts, and TiDB Cloud cluster/billing status."""
    try:
        return await asyncio.to_thread(TiDBService.get_quota_and_usage_stats, refresh)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TiDB stats error: {str(e)}")


class DeleteDateRangeRequest(BaseModel):
    start_date: str
    end_date: Optional[str] = None
    module: Optional[str] = "all"


@app.post('/api/db/delete-range')
async def tidb_delete_date_range(body: DeleteDateRangeRequest):
    """Delete saved TiDB history records for a selected single date or From-To date range."""
    if not TiDBService.is_configured():
        raise HTTPException(status_code=400, detail="TiDB is not configured")
    try:
        res = await asyncio.to_thread(
            TiDBService.delete_by_date_range,
            body.start_date,
            body.end_date,
            body.module or "all",
        )
        return {"status": "ok", **res}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TiDB delete-range error: {str(e)}")
