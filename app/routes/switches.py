from __future__ import annotations

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from app.models.schemas import SwitchChangeDraft
from app.services import audit_service
from app.services.switch_inventory_service import get_grouped_inventory, get_switch_record
from app.services.switch_service import apply_port_change, inspect_described_ports, inspect_open_ports
from app.utils.auth import login_required, role_required
from app.utils.validation import normalize_inventory_type, validate_description, validate_port_name


bp = Blueprint("switches", __name__, url_prefix="/switches")


@bp.route("/<inventory_type>", methods=["GET", "POST"])
@login_required
def inspect(inventory_type: str):
    normalized = normalize_inventory_type(inventory_type)
    grouped = get_grouped_inventory(normalized)
    selected_switch_id = request.form.get("switch_id") if request.method == "POST" else request.args.get("switch_id")
    selected_record = get_switch_record(int(selected_switch_id)) if selected_switch_id else None
    results = []

    if request.method == "POST" and selected_record:
        try:
            results = inspect_described_ports(current_app.config, normalized, selected_record["ip"])
        except Exception as exc:
            flash(str(exc), "danger")

    return render_template(
        "switches/inspect.html",
        inventory_type=normalized,
        grouped=grouped,
        selected_record=selected_record,
        results=results,
    )


@bp.route("/change", methods=["GET", "POST"])
@role_required("operator", "admin")
def change():
    inventory_type = normalize_inventory_type(request.values.get("inventory_type", "ultra"))
    grouped = get_grouped_inventory(inventory_type)
    switch_id = request.form.get("switch_id") or request.args.get("switch_id")
    record = get_switch_record(int(switch_id)) if switch_id else None
    available_ports = []
    pending = session.get("pending_switch_change")

    if request.method == "POST":
        action = request.form.get("action", "load")
        if action == "load" and record:
            try:
                available_ports = inspect_open_ports(current_app.config, inventory_type, record["ip"])
            except Exception as exc:
                flash(str(exc), "danger")
        elif action == "preview" and record:
            try:
                available_ports = inspect_open_ports(current_app.config, inventory_type, record["ip"])
                port = validate_port_name(request.form.get("port", ""))
                if port not in available_ports:
                    raise ValueError("Selected port is no longer available. Refresh and try again.")
                description = validate_description(request.form.get("description", ""))
                draft = SwitchChangeDraft(
                    inventory_type=inventory_type,
                    switch_id=record["id"],
                    switch_name=record["name"],
                    switch_ip=record["ip"],
                    port=port,
                    description=description,
                    enable_port=request.form.get("enable_port") == "on",
                )
                session["pending_switch_change"] = draft.__dict__
                pending = draft.__dict__
            except Exception as exc:
                flash(str(exc), "danger")
        elif action == "confirm":
            if not pending:
                flash("No pending change found. Start again.", "warning")
                return redirect(url_for("switches.change", inventory_type=inventory_type))
            try:
                record = get_switch_record(int(pending["switch_id"]))
                if not record:
                    raise ValueError("Selected switch no longer exists.")
                available_ports = inspect_open_ports(current_app.config, pending["inventory_type"], record["ip"])
                if pending["port"] not in available_ports:
                    raise ValueError("Port state changed before confirmation. Refresh and try again.")
                apply_port_change(
                    current_app.config,
                    pending["inventory_type"],
                    record["ip"],
                    pending["port"],
                    pending["description"],
                    bool(pending["enable_port"]),
                )
                audit_service.log_event(
                    action="switch.port_change",
                    resource_type="switch",
                    resource_id=str(record["id"]),
                    details={
                        "inventory_type": pending["inventory_type"],
                        "switch": record["name"],
                        "ip": record["ip"],
                        "port": pending["port"],
                        "description": pending["description"],
                        "enable_port": bool(pending["enable_port"]),
                    },
                )
                session.pop("pending_switch_change", None)
                flash(f"Applied change to {record['name']} {pending['port']}.", "success")
                return redirect(url_for("switches.change", inventory_type=inventory_type, switch_id=record["id"]))
            except Exception as exc:
                flash(str(exc), "danger")
        elif action == "cancel":
            session.pop("pending_switch_change", None)
            pending = None
            flash("Pending change discarded.", "warning")

    return render_template(
        "switches/change.html",
        inventory_type=inventory_type,
        grouped=grouped,
        selected_record=record,
        available_ports=available_ports,
        pending=pending,
    )
