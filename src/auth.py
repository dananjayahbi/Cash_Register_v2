from __future__ import annotations

import hashlib
from typing import Optional, Tuple

try:
    from .db_manager import DBManager
except ImportError:
    from db_manager import DBManager


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def ensure_default_admin(db: DBManager) -> None:
    # Create default admin if no users exist
    rows = db.query_all("SELECT COUNT(1) FROM users;")
    if rows and rows[0][0] == 0:
        db.execute(
            "INSERT INTO users (username, password_hash, role, theme_preference, referral_code) VALUES (?, ?, ?, ?, ?)",
            ("admin", hash_password("admin"), "admin", "system", "ADMIN-DEFAULT"),
        )


def authenticate(db: DBManager, username: str, password: str) -> Optional[Tuple[int, str]]:
    pw = hash_password(password)
    rows = db.query_all(
        "SELECT id, role FROM users WHERE username = ? AND password_hash = ? LIMIT 1;",
        (username, pw),
    )
    if rows:
        uid, role = rows[0]
        return int(uid), str(role)
    return None
