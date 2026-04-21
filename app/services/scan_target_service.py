from __future__ import annotations

import json
from pathlib import Path


def load_targets(path: Path) -> dict:
    if not path.exists():
        return {"cambium": [], "ubiquiti": []}
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return {
        "cambium": list(dict.fromkeys(data.get("cambium", []))),
        "ubiquiti": list(dict.fromkeys(data.get("ubiquiti", []))),
    }
