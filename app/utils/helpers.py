from __future__ import annotations

from datetime import datetime, timezone


ISO_FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def utcnow_iso() -> str:
    return utcnow().strftime(ISO_FORMAT)


def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    for pattern in (ISO_FORMAT, "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(value, pattern).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def humanize_timestamp(value: str | None) -> str:
    dt = parse_timestamp(value)
    if dt is None:
        return "Never"
    return dt.astimezone().strftime("%Y-%m-%d %H:%M:%S")
