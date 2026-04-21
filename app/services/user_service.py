from __future__ import annotations

import secrets
from pathlib import Path

from app.db import get_db
from app.utils.auth import hash_password, verify_password
from app.utils.helpers import utcnow_iso


def get_user_by_id(user_id: int | None) -> dict | None:
    if not user_id:
        return None
    row = get_db().execute(
        "SELECT id, username, password_hash, role, is_active, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return dict(row) if row else None


def get_user_by_username(username: str) -> dict | None:
    row = get_db().execute(
        "SELECT id, username, password_hash, role, is_active, created_at FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    return dict(row) if row else None


def authenticate(username: str, password: str) -> dict | None:
    user = get_user_by_username(username.strip())
    if not user or not user["is_active"]:
        return None
    if not verify_password(user["password_hash"], password):
        return None
    return user


def ensure_bootstrap_admin(app) -> None:
    db = get_db()
    count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count:
        return

    username = app.config["BOOTSTRAP_ADMIN_USERNAME"]
    password = app.config["BOOTSTRAP_ADMIN_PASSWORD"].strip()
    generated = False

    if not password:
        password = secrets.token_urlsafe(12)
        generated = True

    db.execute(
        """
        INSERT INTO users (username, password_hash, role, is_active, created_at)
        VALUES (?, ?, ?, 1, ?)
        """,
        (username, hash_password(password), app.config["BOOTSTRAP_ADMIN_ROLE"], utcnow_iso()),
    )
    db.commit()

    if generated:
        bootstrap_file = Path(app.config["INSTANCE_PATH"]) / "bootstrap_admin.txt"
        bootstrap_file.write_text(
            (
                "A bootstrap admin user was generated because BOOTSTRAP_ADMIN_PASSWORD was not set.\n"
                f"Username: {username}\n"
                f"Password: {password}\n"
                "Rotate this password immediately and delete this file after first sign-in.\n"
            ),
            encoding="utf-8",
        )
