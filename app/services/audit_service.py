from __future__ import annotations

import json

from flask import g, has_request_context, request

from app.db import get_db
from app.utils.helpers import utcnow_iso


def log_event(action: str, resource_type: str, resource_id: str | None = None, details: dict | None = None) -> None:
    user = getattr(g, "user", None)
    db = get_db()
    db.execute(
        """
        INSERT INTO audit_logs (
            actor_user_id, actor_username, action, resource_type, resource_id,
            details_json, remote_addr, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user["id"] if user else None,
            user["username"] if user else "system",
            action,
            resource_type,
            resource_id,
            json.dumps(details or {}, sort_keys=True),
            request.remote_addr if has_request_context() else None,
            utcnow_iso(),
        ),
    )
    db.commit()


def recent_events(limit: int = 10) -> list[dict]:
    rows = get_db().execute(
        """
        SELECT id, actor_username, action, resource_type, resource_id, details_json, created_at
        FROM audit_logs
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]
