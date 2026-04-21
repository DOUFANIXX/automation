from __future__ import annotations

from flask import Blueprint, jsonify


bp = Blueprint("health", __name__)


@bp.get("/healthz")
def healthcheck():
    return jsonify({"status": "ok"})
