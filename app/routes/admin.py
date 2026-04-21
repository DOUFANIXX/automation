from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.services import audit_service
from app.services.switch_inventory_service import add_switch_record, delete_switch_record, list_inventory
from app.utils.auth import role_required


bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/switches", methods=["GET", "POST"])
@role_required("admin")
def switches():
    if request.method == "POST":
        action = request.form.get("action", "add")
        if action == "add":
            try:
                new_id = add_switch_record(
                    {
                        "inventory_type": request.form.get("inventory_type", ""),
                        "city": request.form.get("city", ""),
                        "area": request.form.get("area", ""),
                        "site": request.form.get("site", ""),
                        "name": request.form.get("name", ""),
                        "ip": request.form.get("ip", ""),
                        "notes": request.form.get("notes", ""),
                    }
                )
                audit_service.log_event("inventory.switch_added", "switch_inventory", str(new_id), {"name": request.form.get("name", "")})
                flash("Switch record added.", "success")
            except Exception as exc:
                flash(str(exc), "danger")
        elif action == "delete":
            try:
                record = delete_switch_record(int(request.form.get("switch_id", "0")))
                if record:
                    audit_service.log_event(
                        "inventory.switch_deleted",
                        "switch_inventory",
                        str(record["id"]),
                        {"name": record["name"], "ip": record["ip"]},
                    )
                    flash("Switch record deleted.", "success")
            except Exception as exc:
                flash(str(exc), "danger")
        return redirect(url_for("admin.switches"))

    records = list_inventory()
    return render_template("admin/switches.html", records=records)
