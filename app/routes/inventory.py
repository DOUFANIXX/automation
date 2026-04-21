from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.services import audit_service
from app.services.jobs_service import latest_successful_run
from app.services.inventory_service import distinct_values, list_devices
from app.utils.auth import login_required, role_required
from app.utils.validation import normalize_vendor


bp = Blueprint("inventory", __name__, url_prefix="/inventory")


@bp.get("/<vendor>")
@login_required
def view_inventory(vendor: str):
    normalized = normalize_vendor(vendor)
    query = (request.args.get("q") or "").strip()
    sector = (request.args.get("sector") or "").strip()
    device_type = (request.args.get("device_type") or "").strip()

    devices = list_devices(normalized, query=query, sector=sector, device_type=device_type)
    return render_template(
        "inventory/list.html",
        vendor=normalized,
        devices=devices,
        total=len(devices),
        query=query,
        sectors=distinct_values(normalized, "sector_name"),
        device_types=distinct_values(normalized, "device_type"),
        selected_sector=sector,
        selected_device_type=device_type,
        latest_run=latest_successful_run(normalized),
    )


@bp.post("/run/<vendor>")
@role_required("operator", "admin")
def run_manual_scan(vendor: str):
    normalized = normalize_vendor(vendor)
    job_manager = request.environ["job_manager"]
    accepted, job_id = job_manager.enqueue_scan(normalized, request.environ.get("current_user_id"), "manual")
    if accepted:
        audit_service.log_event("scan.manual_triggered", "job", str(job_id), {"vendor": normalized})
        flash(f"{normalized.title()} scan queued as job #{job_id}.", "success")
    else:
        flash(f"A {normalized} scan is already queued or running.", "warning")
    return redirect(url_for("inventory.view_inventory", vendor=normalized))
