from __future__ import annotations

import json
from pathlib import Path

from app.db import get_db
from app.utils.helpers import utcnow_iso
from app.utils.validation import is_valid_ip, normalize_inventory_type


def seed_inventory_from_files(app) -> None:
    db = get_db()
    existing = db.execute("SELECT COUNT(*) FROM switch_inventory").fetchone()[0]
    if existing:
        return

    seed_files = {
        "ultra": Path(app.config["SWITCH_INVENTORY_SEED_FILE"]),
        "ht": Path(app.config["HT_SWITCH_INVENTORY_SEED_FILE"]),
    }
    timestamp = utcnow_iso()

    for inventory_type, path in seed_files.items():
        if not path.exists():
            continue
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)

        if inventory_type == "ultra":
            for city, areas in data.items():
                for area, switches in areas.items():
                    for name, info in switches.items():
                        db.execute(
                            """
                            INSERT OR IGNORE INTO switch_inventory (
                                inventory_type, city, area, site, name, ip, notes, created_at, updated_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (inventory_type, city, area, None, name, info["ip"], "", timestamp, timestamp),
                        )
        else:
            for site, switches in data.items():
                for name, info in switches.items():
                    db.execute(
                        """
                        INSERT OR IGNORE INTO switch_inventory (
                            inventory_type, city, area, site, name, ip, notes, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (inventory_type, None, None, site, name, info["ip"], "", timestamp, timestamp),
                    )
    db.commit()


def get_grouped_inventory(inventory_type: str) -> dict:
    normalized = normalize_inventory_type(inventory_type)
    rows = get_db().execute(
        """
        SELECT id, inventory_type, city, area, site, name, ip, notes
        FROM switch_inventory
        WHERE inventory_type = ?
        ORDER BY COALESCE(city, site, ''), COALESCE(area, ''), name
        """,
        (normalized,),
    ).fetchall()

    if normalized == "ultra":
        grouped: dict[str, dict[str, list[dict]]] = {}
        for row in rows:
            item = dict(row)
            grouped.setdefault(item["city"], {}).setdefault(item["area"], []).append(item)
        return grouped

    grouped: dict[str, list[dict]] = {}
    for row in rows:
        item = dict(row)
        grouped.setdefault(item["site"], []).append(item)
    return grouped


def list_inventory(inventory_type: str | None = None) -> list[dict]:
    sql = """
        SELECT id, inventory_type, city, area, site, name, ip, notes, created_at, updated_at
        FROM switch_inventory
    """
    params: tuple = ()
    if inventory_type:
        sql += " WHERE inventory_type = ?"
        params = (normalize_inventory_type(inventory_type),)
    sql += " ORDER BY inventory_type, COALESCE(city, site, ''), COALESCE(area, ''), name"
    return [dict(row) for row in get_db().execute(sql, params).fetchall()]


def get_switch_record(switch_id: int) -> dict | None:
    row = get_db().execute(
        """
        SELECT id, inventory_type, city, area, site, name, ip, notes
        FROM switch_inventory
        WHERE id = ?
        """,
        (switch_id,),
    ).fetchone()
    return dict(row) if row else None


def add_switch_record(payload: dict) -> int:
    inventory_type = normalize_inventory_type(payload["inventory_type"])
    ip = payload["ip"].strip()
    if not is_valid_ip(ip):
        raise ValueError("Invalid IP address.")

    name = payload["name"].strip()
    if len(name) < 2:
        raise ValueError("Switch name is too short.")

    timestamp = utcnow_iso()
    db = get_db()
    db.execute(
        """
        INSERT INTO switch_inventory (
            inventory_type, city, area, site, name, ip, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            inventory_type,
            payload.get("city") or None,
            payload.get("area") or None,
            payload.get("site") or None,
            name,
            ip,
            (payload.get("notes") or "").strip(),
            timestamp,
            timestamp,
        ),
    )
    db.commit()
    return db.execute("SELECT last_insert_rowid()").fetchone()[0]


def delete_switch_record(switch_id: int) -> dict | None:
    record = get_switch_record(switch_id)
    if not record:
        return None
    db = get_db()
    db.execute("DELETE FROM switch_inventory WHERE id = ?", (switch_id,))
    db.commit()
    return record
