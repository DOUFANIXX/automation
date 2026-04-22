from __future__ import annotations

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from app.services import audit_service
from app.services.job_runner import scan_readiness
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
        scan_state=scan_readiness(current_app, normalized),
    )


@bp.post("/run/<vendor>")
@role_required("operator", "admin")
def run_manual_scan(vendor: str):
    normalized = normalize_vendor(vendor)
    scan_state = scan_readiness(current_app, normalized)
    if not scan_state["ready"]:
        audit_service.log_event(
            "scan.manual_rejected",
            "job",
            None,
            {
                "vendor": normalized,
                "outcome": "blocked",
                "summary": scan_state["reason"],
                "targets": scan_state["targets"],
                "credentials_configured": scan_state["credentials_configured"],
            },
        )
        flash(f"Manual scan blocked: {scan_state['reason']}", "danger")
        return redirect(url_for("inventory.view_inventory", vendor=normalized))

    job_manager = request.environ["job_manager"]
    accepted, job_id = job_manager.enqueue_scan(normalized, request.environ.get("current_user_id"), "manual")
    if accepted:
        audit_service.log_event(
            "scan.manual_triggered",
            "job",
            str(job_id),
            {
                "vendor": normalized,
                "outcome": "queued",
                "summary": f"{normalized.title()} manual scan queued.",
                "targets": scan_state["targets"],
                "credentials_configured": scan_state["credentials_configured"],
                "trigger_source": "manual",
            },
        )
        flash(f"{normalized.title()} scan queued as job #{job_id}.", "success")
    else:
        audit_service.log_event(
            "scan.manual_rejected",
            "job",
            str(job_id) if job_id else None,
            {
                "vendor": normalized,
                "outcome": "blocked",
                "summary": f"{normalized.title()} scan request rejected because another scan is already queued or running.",
                "targets": scan_state["targets"],
            },
        )
        flash(f"A {normalized} scan is already queued or running.", "warning")
    return redirect(url_for("inventory.view_inventory", vendor=normalized))
