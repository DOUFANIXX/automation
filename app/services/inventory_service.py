from __future__ import annotations

import json

from app.db import get_db
from app.utils.helpers import utcnow_iso
from app.utils.validation import normalize_vendor


def upsert_devices(vendor: str, devices: list[dict]) -> int:
    normalized = normalize_vendor(vendor)
    db = get_db()
    timestamp = utcnow_iso()
    processed = 0

    for device in devices:
        mac = (device.get("mac") or "").strip()
        if not mac:
            continue
        db.execute(
            """
            INSERT INTO devices (
                vendor, mac, username, device_type, firmware, ip, rssi,
                sector_name, sector_ip, source_ip, raw_json, last_seen_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(vendor, mac) DO UPDATE SET
                username=excluded.username,
                device_type=excluded.device_type,
                firmware=excluded.firmware,
                ip=excluded.ip,
                rssi=excluded.rssi,
                sector_name=excluded.sector_name,
                sector_ip=excluded.sector_ip,
                source_ip=excluded.source_ip,
                raw_json=excluded.raw_json,
                last_seen_at=excluded.last_seen_at,
                updated_at=excluded.updated_at
            """,
            (
                normalized,
                mac,
                device.get("username"),
                device.get("device_type"),
                device.get("firmware"),
                device.get("ip"),
                device.get("rssi"),
                device.get("sector_name"),
                device.get("sector_ip"),
                device.get("source_ip"),
                json.dumps(device, sort_keys=True),
                device.get("timestamp") or timestamp,
                timestamp,
            ),
        )
        processed += 1

    db.commit()
    return processed


def list_devices(vendor: str, query: str = "", sector: str = "", device_type: str = "") -> list[dict]:
    normalized = normalize_vendor(vendor)
    sql = """
        SELECT id, vendor, mac, username, device_type, firmware, ip, rssi,
               sector_name, sector_ip, source_ip, last_seen_at, updated_at
        FROM devices
        WHERE vendor = ?
    """
    params: list = [normalized]

    if query:
        term = f"%{query.strip().lower()}%"
        sql += """
            AND (
                LOWER(mac) LIKE ? OR LOWER(COALESCE(username, '')) LIKE ? OR
                LOWER(COALESCE(ip, '')) LIKE ? OR LOWER(COALESCE(sector_name, '')) LIKE ?
            )
        """
        params.extend([term, term, term, term])
    if sector:
        sql += " AND sector_name = ?"
        params.append(sector)
    if device_type:
        sql += " AND device_type = ?"
        params.append(device_type)

    sql += " ORDER BY LOWER(COALESCE(username, mac)) ASC"
    return [dict(row) for row in get_db().execute(sql, tuple(params)).fetchall()]


def distinct_values(vendor: str, column: str) -> list[str]:
    normalized = normalize_vendor(vendor)
    if column not in {"sector_name", "device_type"}:
        return []
    rows = get_db().execute(
        f"""
        SELECT DISTINCT {column} AS value
        FROM devices
        WHERE vendor = ? AND {column} IS NOT NULL AND {column} != ''
        ORDER BY value
        """,
        (normalized,),
    ).fetchall()
    return [row["value"] for row in rows]


def counts_by_vendor() -> dict[str, int]:
    rows = get_db().execute("SELECT vendor, COUNT(*) AS total FROM devices GROUP BY vendor").fetchall()
    counts = {"cambium": 0, "ubiquiti": 0}
    for row in rows:
        counts[row["vendor"]] = row["total"]
    return counts
