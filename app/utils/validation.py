from __future__ import annotations

import ipaddress
import re


DESCRIPTION_RE = re.compile(r"^[A-Za-z0-9 _./()#+:-]{3,80}$")
PORT_RE = re.compile(r"^(GigabitEthernet0/0|GE1/0)/\d+$")


def is_valid_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def validate_description(value: str) -> str:
    cleaned = (value or "").strip()
    if not DESCRIPTION_RE.match(cleaned):
        raise ValueError(
            "Description must be 3-80 chars and use letters, numbers, spaces, or common network punctuation."
        )
    return cleaned


def validate_port_name(value: str) -> str:
    cleaned = (value or "").strip()
    if not PORT_RE.match(cleaned):
        raise ValueError("Invalid port selection.")
    return cleaned


def normalize_vendor(value: str) -> str:
    cleaned = (value or "").strip().lower()
    if cleaned not in {"cambium", "ubiquiti"}:
        raise ValueError("Unsupported vendor.")
    return cleaned


def normalize_inventory_type(value: str) -> str:
    cleaned = (value or "").strip().lower()
    if cleaned not in {"ultra", "ht"}:
        raise ValueError("Unsupported switch inventory type.")
    return cleaned
