"""Central configuration for TruthLens AI."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"          # drop downloaded datasets here
MODELS_DIR = BASE_DIR / "models"
METRICS_PATH = MODELS_DIR / "metrics.json"

for _d in (DATA_DIR, RAW_DIR, MODELS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- database
# Default is SQLite (zero setup). To use MySQL:
#   set TRUTHLENS_DB=mysql and the MYSQL_* variables below, then `pip install pymysql`.
DB_BACKEND = os.getenv("TRUTHLENS_DB", "sqlite").lower()
SQLITE_PATH = DATA_DIR / "truthlens.db"
MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DB", "truthlens"),
}

# ---------------------------------------------------------------- limits
MAX_PDF_MB = 10
MAX_PDF_PAGES = 50
MAX_BATCH_ROWS = 500
MIN_TEXT_CHARS = 10
MAX_TEXT_CHARS = 200_000

# ---------------------------------------------------------------- content types
# label 1 = "threat" class (fake / spam / phishing), label 0 = "safe" class.
CONTENT_TYPES = {
    "news": {
        "title": "News",
        "threat_label": "Fake",
        "safe_label": "Real",
        "threat_title": "Fake News Detected!",
        "safe_title": "Real News Detected!",
        "threat_msg": "This article shows patterns commonly linked to fake or misleading news.",
        "safe_msg": "This article appears to be genuine.",
    },
    "sms": {
        "title": "SMS",
        "threat_label": "Spam",
        "safe_label": "Legitimate",
        "threat_title": "Spam Detected!",
        "safe_title": "SMS Looks Legitimate",
        "threat_msg": "This SMS is likely to be spam.",
        "safe_msg": "No strong spam patterns were found in this SMS.",
    },
    "email": {
        "title": "Email",
        "threat_label": "Phishing",
        "safe_label": "Legitimate",
        "threat_title": "Phishing Email Detected!",
        "safe_title": "Email Looks Legitimate",
        "threat_msg": "This email may be a phishing attempt.",
        "safe_msg": "No strong phishing patterns were found in this email.",
    },
}
KINDS = list(CONTENT_TYPES)
