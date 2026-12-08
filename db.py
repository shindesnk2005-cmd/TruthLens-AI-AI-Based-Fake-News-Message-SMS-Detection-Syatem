"""Database layer: users, analysis history, settings, feedback.

SQLite is used by default (no setup). Set TRUTHLENS_DB=mysql for MySQL (see config.py).
All queries are parameterised - never build SQL by string-formatting user input.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime

import pandas as pd

from .config import DB_BACKEND, MYSQL_CONFIG, SQLITE_PATH

IS_MYSQL = DB_BACKEND == "mysql"
_PK = "INT AUTO_INCREMENT PRIMARY KEY" if IS_MYSQL else "INTEGER PRIMARY KEY AUTOINCREMENT"

SCHEMA = [
    f"""CREATE TABLE IF NOT EXISTS users (
        id {_PK},
        name VARCHAR(100) NOT NULL,
        email VARCHAR(190) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        created_at DATETIME NOT NULL)""",
    f"""CREATE TABLE IF NOT EXISTS analysis_history (
        id {_PK},
        user_id INT NOT NULL,
        content_type VARCHAR(20) NOT NULL,
        input_snippet TEXT,
        result_label VARCHAR(30) NOT NULL,
        is_threat INT NOT NULL,
        threat_prob REAL NOT NULL,
        risk_score INT NOT NULL,
        risk_level VARCHAR(20) NOT NULL,
        model_name VARCHAR(50),
        created_at DATETIME NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS user_settings (
        user_id INT PRIMARY KEY,
        theme VARCHAR(10) NOT NULL,
        default_type VARCHAR(20) NOT NULL,
        save_history INT NOT NULL,
        notifications INT NOT NULL)""",
    f"""CREATE TABLE IF NOT EXISTS feedback (
        id {_PK},
        history_id INT NOT NULL,
        user_id INT NOT NULL,
        correct INT NOT NULL,
        created_at DATETIME NOT NULL)""",
]

DEFAULT_SETTINGS = {"theme": "Light", "default_type": "Any Text", "save_history": True, "notifications": True}
HISTORY_COLUMNS = ["id", "content_type", "input_snippet", "result_label", "is_threat",
                   "threat_prob", "risk_score", "risk_level", "model_name", "created_at"]


# ------------------------------------------------------------------ plumbing
@contextmanager
def _conn():
    if IS_MYSQL:
        import pymysql

        conn = pymysql.connect(**MYSQL_CONFIG, cursorclass=pymysql.cursors.DictCursor)
    else:
        conn = sqlite3.connect(SQLITE_PATH)
        conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _sql(q: str) -> str:
    return q.replace("?", "%s") if IS_MYSQL else q


def _execute(q: str, params: tuple = ()) -> tuple[list[dict], int | None]:
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute(_sql(q), params)
        rows = [dict(r) for r in cur.fetchall()] if cur.description else []
        return rows, cur.lastrowid


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def init_db() -> None:
    for stmt in SCHEMA:
        _execute(stmt)


# ------------------------------------------------------------------ passwords (PBKDF2, stdlib only)
def hash_password(password: str, iterations: int = 240_000) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _algo, iters, salt, digest = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iters))
        return hmac.compare_digest(dk.hex(), digest)
    except (ValueError, TypeError):
        return False


# ------------------------------------------------------------------ users
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def create_user(name: str, email: str, password: str) -> tuple[bool, str]:
    name, email = (name or "").strip(), (email or "").strip().lower()
    if not name:
        return False, "Please enter your name."
    if not EMAIL_RE.match(email):
        return False, "Please enter a valid email address."
    if len(password or "") < 8:
        return False, "Password must be at least 8 characters."
    rows, _ = _execute("SELECT id FROM users WHERE email = ?", (email,))
    if rows:
        return False, "An account with this email already exists."
    _execute("INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
             (name, email, hash_password(password), _now()))
    return True, "Account created. You can log in now."


def authenticate(email: str, password: str) -> dict | None:
    rows, _ = _execute("SELECT id, name, email, password_hash FROM users WHERE email = ?",
                       ((email or "").strip().lower(),))
    if rows and verify_password(password or "", rows[0]["password_hash"]):
        return {"id": rows[0]["id"], "name": rows[0]["name"], "email": rows[0]["email"]}
    return None


# ------------------------------------------------------------------ history
def save_analysis(user_id: int, result: dict) -> int:
    _, new_id = _execute(
        """INSERT INTO analysis_history
           (user_id, content_type, input_snippet, result_label, is_threat, threat_prob,
            risk_score, risk_level, model_name, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, result["kind"], result["snippet"], result["label"], int(result["is_threat"]),
         float(result["threat_prob"]), int(result["risk_score"]), result["risk_level"],
         result.get("model_name"), _now()),
    )
    return int(new_id)


def get_history(user_id: int, kind: str | None = None, outcome: str | None = None,
                search: str | None = None, limit: int = 2000) -> pd.DataFrame:
    """outcome: None/'all' | 'threat' | 'safe'"""
    q = ("SELECT id, content_type, input_snippet, result_label, is_threat, threat_prob, "
         "risk_score, risk_level, model_name, created_at FROM analysis_history WHERE user_id = ?")
    params: list = [user_id]
    if kind and kind != "all":
        q += " AND content_type = ?"
        params.append(kind)
    if outcome in ("threat", "safe"):
        q += " AND is_threat = ?"
        params.append(1 if outcome == "threat" else 0)
    if search:
        q += " AND input_snippet LIKE ?"
        params.append(f"%{search}%")
    q += f" ORDER BY created_at DESC, id DESC LIMIT {int(limit)}"
    rows, _ = _execute(q, tuple(params))
    df = pd.DataFrame(rows, columns=HISTORY_COLUMNS)
    if not df.empty:
        df["created_at"] = pd.to_datetime(df["created_at"])
        df["is_threat"] = df["is_threat"].astype(int)
        df["threat_prob"] = df["threat_prob"].astype(float)
    return df


def clear_history(user_id: int) -> None:
    _execute("DELETE FROM analysis_history WHERE user_id = ?", (user_id,))


# ------------------------------------------------------------------ settings
def get_settings(user_id: int) -> dict:
    rows, _ = _execute("SELECT theme, default_type, save_history, notifications FROM user_settings WHERE user_id = ?",
                       (user_id,))
    if not rows:
        return dict(DEFAULT_SETTINGS)
    r = rows[0]
    return {"theme": r["theme"], "default_type": r["default_type"],
            "save_history": bool(r["save_history"]), "notifications": bool(r["notifications"])}


def save_settings(user_id: int, s: dict) -> None:
    vals = (s["theme"], s["default_type"], int(s["save_history"]), int(s["notifications"]))
    rows, _ = _execute("SELECT user_id FROM user_settings WHERE user_id = ?", (user_id,))
    if rows:
        _execute("UPDATE user_settings SET theme = ?, default_type = ?, save_history = ?, notifications = ? "
                 "WHERE user_id = ?", vals + (user_id,))
    else:
        _execute("INSERT INTO user_settings (theme, default_type, save_history, notifications, user_id) "
                 "VALUES (?, ?, ?, ?, ?)", vals + (user_id,))


# ------------------------------------------------------------------ feedback
def add_feedback(history_id: int, user_id: int, correct: bool) -> None:
    _execute("INSERT INTO feedback (history_id, user_id, correct, created_at) VALUES (?, ?, ?, ?)",
             (history_id, user_id, int(correct), _now()))
