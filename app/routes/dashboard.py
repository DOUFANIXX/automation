from __future__ import annotations

from flask import Blueprint, current_app, render_template

from app.services.dashboard_service import build_dashboard
from app.utils.auth import login_required


bp = Blueprint("dashboard", __name__)


@bp.get("/")
@login_required
def index():
    context = build_dashboard(current_app)
    return render_template("dashboard/index.html", **context)
