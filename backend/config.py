# Brandcentral TrackShip Configuration Settings
import os

try:
    from dotenv import load_dotenv
    _root_env = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if os.path.exists(_root_env):
        load_dotenv(_root_env)
except Exception:
    pass

# TiDB PostgreSQL Connection, Management API Keys & Scheduled Cleanup Secret
TIDB_DATABASE_URL = os.environ.get("TIDB_DATABASE_URL", "").strip()
CLEANUP_SECRET = os.environ.get("CLEANUP_SECRET", "bc_tidb_cleanup_2026_x9k4m2").strip()
TIDB_PUBLIC_KEY = os.environ.get("TIDB_PUBLIC_KEY", "").strip()
TIDB_PRIVATE_KEY = os.environ.get("TIDB_PRIVATE_KEY", "").strip()
TIDB_CLUSTER_ID = os.environ.get("TIDB_CLUSTER_ID", "").strip()

# Secret key for session/token verification
SECRET_KEY = os.environ.get("TRACKSHIP_SECRET_KEY", "brandcentral_secret_key_2026_safe")

# User credentials and role definitions
# Role options: 'admin', 'sale', 'return'
USERS = {
    "admin@brandcentral.in": {
        "password": "Admin@938270",
        "role": "admin",
        "name": "Admin Portal"
    },
    "sale@brandcentral.in": {
        "password": "Sale@123",
        "role": "sale",
        "name": "Sale Department"
    },
    "return@brandcentral.in": {
        "password": "Return@123",
        "role": "return",
        "name": "Return Department"
    }
}

# Concurrency & Worker Limits (Optimized for fast tracking and low memory)
MAX_GLOBAL_DATA_WORKERS = 8       # Fast Track API mode (distributed across per-courier limits)
MAX_GLOBAL_SCREENSHOT_WORKERS = 1 # Playwright Image Mode (strict 1 to protect 512MB RAM)
CHUNK_SIZE = 50                   # Batch chunking to prevent memory ballooning
