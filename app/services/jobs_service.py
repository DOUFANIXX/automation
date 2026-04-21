from __future__ import annotations

import json
from datetime import timedelta

from app.db import get_db
from app.utils.helpers import parse_timestamp, utcnow, utcnow_iso


def create_job(job_type: str, vendor: str | None, trigger_source: str, requested_by: int | None) -> int:
    db = get_db()
    db.execute(
        """
        INSERT INTO jobs (job_type, vendor, trigger_source, status, requested_by, message, meta_json, created_at)
        VALUES (?, ?, ?, 'queued', ?, '', '{}', ?)
        """,
        (job_type, vendor, trigger_source, requested_by, utcnow_iso()),
    )
    db.commit()
    return db.execute("SELECT last_insert_rowid()").fetchone()[0]


def mark_job_running(job_id: int) -> None:
    db = get_db()
    db.execute("UPDATE jobs SET status = 'running', started_at = ? WHERE id = ?", (utcnow_iso(), job_id))
    db.commit()


def mark_job_finished(job_id: int, status: str, message: str = "", meta: dict | None = None) -> None:
    db = get_db()
    db.execute(
        """
        UPDATE jobs
        SET status = ?, message = ?, meta_json = ?, finished_at = ?
        WHERE id = ?
        """,
        (status, message, json.dumps(meta or {}, sort_keys=True), utcnow_iso(), job_id),
    )
    db.commit()


def list_recent_jobs(limit: int = 20) -> list[dict]:
    rows = get_db().execute(
        """
        SELECT id, job_type, vendor, trigger_source, status, requested_by,
               message, meta_json, created_at, started_at, finished_at
        FROM jobs
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]


def latest_successful_run(vendor: str) -> dict | None:
    row = get_db().execute(
        """
        SELECT id, vendor, finished_at, created_at, meta_json
        FROM jobs
        WHERE job_type = 'scan' AND vendor = ? AND status = 'success'
        ORDER BY id DESC
        LIMIT 1
        """,
        (vendor,),
    ).fetchone()
    return dict(row) if row else None


def is_scan_running(vendor: str) -> bool:
    row = get_db().execute(
        """
        SELECT 1
        FROM jobs
        WHERE job_type = 'scan' AND vendor = ? AND status IN ('queued', 'running')
        LIMIT 1
        """,
        (vendor,),
    ).fetchone()
    return row is not None


def should_schedule(vendor: str, interval_minutes: int) -> bool:
    if is_scan_running(vendor):
        return False
    latest = latest_successful_run(vendor)
    if latest is None:
        return True
    finished_at = parse_timestamp(latest["finished_at"] or latest["created_at"])
    if finished_at is None:
        return True
    return utcnow() - finished_at >= timedelta(minutes=interval_minutes)
