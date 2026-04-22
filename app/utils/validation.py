from __future__ import annotations

import ipaddress
import re


DESCRIPTION_RE = re.compile(r"^[A-Za-z0-9 _./()#+:-]{3,80}$")
PORT_RE = re.compile(r"^(GigabitEthernet0/0|GE1/0)/\d+$")
TEXT_RE = re.compile(r"^[A-Za-z0-9 _./()#+:-]{2,80}$")
NOTES_RE = re.compile(r"^[A-Za-z0-9 _./()#+:,\-]{0,160}$")


class FormValidationError(ValueError):
    def __init__(self, message: str, field_errors: dict[str, str] | None = None):
        super().__init__(message)
        self.field_errors = field_errors or {}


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


def validate_positive_int(value: str, label: str) -> int:
    cleaned = (value or "").strip()
    if not cleaned.isdigit():
        raise ValueError(f"Select a valid {label}.")
    parsed = int(cleaned)
    if parsed <= 0:
        raise ValueError(f"Select a valid {label}.")
    return parsed


def validate_switch_inventory_payload(payload: dict) -> dict:
    errors: dict[str, str] = {}

    try:
        inventory_type = normalize_inventory_type(payload.get("inventory_type", ""))
    except ValueError:
        inventory_type = ""
        errors["inventory_type"] = "Choose a supported inventory type."

    name = _required_text(payload.get("name", ""), "Switch name", errors, "name")
    ip = (payload.get("ip") or "").strip()
    if not ip:
        errors["ip"] = "IP address is required."
    elif not is_valid_ip(ip):
        errors["ip"] = "Enter a valid IPv4 or IPv6 address."

    city = _optional_text(payload.get("city", ""), "City", errors, "city")
    area = _optional_text(payload.get("area", ""), "Area", errors, "area")
    site = _optional_text(payload.get("site", ""), "Site", errors, "site")
    notes = _optional_notes(payload.get("notes", ""), errors, "notes")

    if inventory_type == "ultra":
        if not city:
            errors["city"] = "City is required for Ultra inventory records."
        if not area:
            errors["area"] = "Area is required for Ultra inventory records."
    elif inventory_type == "ht":
        if not site:
            errors["site"] = "Site is required for HT inventory records."

    if errors:
        raise FormValidationError("Correct the highlighted fields and try again.", errors)

    return {
        "inventory_type": inventory_type,
        "city": city,
        "area": area,
        "site": site,
        "name": name,
        "ip": ip,
        "notes": notes,
    }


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


def _required_text(value: str, label: str, errors: dict[str, str], field_name: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        errors[field_name] = f"{label} is required."
        return ""
    if not TEXT_RE.match(cleaned):
        errors[field_name] = f"{label} must be 2-80 chars and use safe operational text."
    return cleaned


def _optional_text(value: str, label: str, errors: dict[str, str], field_name: str) -> str:
    cleaned = (value or "").strip()
    if cleaned and not TEXT_RE.match(cleaned):
        errors[field_name] = f"{label} must be 2-80 chars and use safe operational text."
    return cleaned


def _optional_notes(value: str, errors: dict[str, str], field_name: str) -> str:
    cleaned = (value or "").strip()
    if cleaned and not NOTES_RE.match(cleaned):
        errors[field_name] = "Notes must be 160 chars or fewer and use safe operational text."
    return cleaned
