from __future__ import annotations

from flask import Blueprint, g, redirect, render_template, request, url_for

from app.services import audit_service, user_service
from app.utils.auth import login_user, logout_user


bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("dashboard.index"))

    error = None
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        user = user_service.authenticate(username, password)
        if user is None:
            error = "Invalid username or password."
        else:
            login_user(user)
            audit_service.log_event("auth.login", "user", str(user["id"]), {"username": user["username"]})
            next_url = request.args.get("next")
            return redirect(next_url or url_for("dashboard.index"))
    return render_template("auth/login.html", error=error)


@bp.post("/logout")
def logout():
    if g.user:
        audit_service.log_event("auth.logout", "user", str(g.user["id"]), {"username": g.user["username"]})
    logout_user()
    return redirect(url_for("auth.login"))
