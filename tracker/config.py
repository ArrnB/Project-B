import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

PORT = int(os.environ.get("PORT", 4000))
DB_FILE = os.environ.get("DB_FILE", str(ROOT / "data" / "tracker.db"))
TIMEZONE = os.environ.get("APP_TIMEZONE", "Asia/Kolkata")
SECURE_COOKIES = os.environ.get("APP_ENV") == "production"
SESSION_DAYS = 7
