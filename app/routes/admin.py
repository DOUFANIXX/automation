from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.services import audit_service
from app.services.switch_inventory_service import add_switch_record, delete_switch_record, list_inventory
from app.utils.auth import role_required
from app.utils.validation import FormValidationError, validate_positive_int, validate_switch_inventory_payload


bp = Blueprint("admin", __name__, url_prefix="/admin")


def _default_form_data() -> dict:
    return {
        "inventory_type": "ultra",
        "city": "",
        "area": "",
        "site": "",
        "name": "",
        "ip": "",
        "notes": "",
    }


@bp.route("/switches", methods=["GET", "POST"])
@role_required("admin")
def switches():
    form_data = _default_form_data()
    form_errors: dict[str, str] = {}
    page_feedback = None

    if request.method == "POST":
        action = request.form.get("action", "add")
        if action == "add":
            form_data.update(
                {
                    "inventory_type": request.form.get("inventory_type", "ultra"),
                    "city": request.form.get("city", ""),
                    "area": request.form.get("area", ""),
                    "site": request.form.get("site", ""),
                    "name": request.form.get("name", ""),
                    "ip": request.form.get("ip", ""),
                    "notes": request.form.get("notes", ""),
                }
            )
            try:
                cleaned = validate_switch_inventory_payload(form_data)
                new_id = add_switch_record(cleaned)
                audit_service.log_event(
                    "inventory.switch_added",
                    "switch_inventory",
                    str(new_id),
                    {
                        "outcome": "success",
                        "summary": f"Added switch record {cleaned['name']} ({cleaned['ip']}).",
                        **cleaned,
                    },
                )
                flash("Switch record added.", "success")
                return redirect(url_for("admin.switches"))
            except FormValidationError as exc:
                form_errors = exc.field_errors
                page_feedback = {"tone": "warning", "title": "Validation error", "message": str(exc)}
                audit_service.log_event(
                    "inventory.switch_add_rejected",
                    "switch_inventory",
                    None,
                    {
                        "outcome": "validation_error",
                        "summary": str(exc),
                        "attempted": {key: form_data.get(key, "") for key in ("inventory_type", "city", "area", "site", "name", "ip")},
                        "field_errors": form_errors,
                    },
                )
            except Exception as exc:
                page_feedback = {
                    "tone": "danger",
                    "title": "Inventory update failed",
                    "message": "The switch record could not be saved. Check the entered values and try again.",
                }
                audit_service.log_event(
                    "inventory.switch_add_failed",
                    "switch_inventory",
                    None,
                    {
                        "outcome": "failed",
                        "summary": str(exc),
                        "attempted": {key: form_data.get(key, "") for key in ("inventory_type", "city", "area", "site", "name", "ip")},
                    },
                )
        elif action == "delete":
            try:
                switch_id = validate_positive_int(request.form.get("switch_id", ""), "switch record")
                record = delete_switch_record(switch_id)
                if not record:
                    raise ValueError("That switch record no longer exists.")
                audit_service.log_event(
                    "inventory.switch_deleted",
                    "switch_inventory",
                    str(record["id"]),
                    {
                        "outcome": "success",
                        "summary": f"Deleted switch record {record['name']} ({record['ip']}).",
                        "inventory_type": record["inventory_type"],
                        "name": record["name"],
                        "ip": record["ip"],
                        "city": record["city"],
                        "area": record["area"],
                        "site": record["site"],
                    },
                )
                flash("Switch record deleted.", "success")
                return redirect(url_for("admin.switches"))
            except Exception as exc:
                page_feedback = {
                    "tone": "danger",
                    "title": "Delete failed",
                    "message": str(exc),
                }
                audit_service.log_event(
                    "inventory.switch_delete_rejected",
                    "switch_inventory",
                    request.form.get("switch_id", "") or None,
                    {
                        "outcome": "failed",
                        "summary": str(exc),
                        "switch_id": request.form.get("switch_id", ""),
                    },
                )

    records = list_inventory()
    return render_template(
        "admin/switches.html",
        records=records,
        form_data=form_data,
        form_errors=form_errors,
        page_feedback=page_feedback,
    )
