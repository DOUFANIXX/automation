from __future__ import annotations

from flask import Blueprint, render_template

from app.services.jobs_service import list_recent_jobs
from app.utils.auth import login_required


bp = Blueprint("jobs", __name__, url_prefix="/jobs")


@bp.get("/")
@login_required
def list_jobs():
    return render_template("jobs/list.html", jobs=list_recent_jobs(limit=30))
