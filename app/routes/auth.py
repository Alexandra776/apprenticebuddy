"""Register, log in and log out."""
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for

from app.container import get_services
from app.errors import AuthError, ValidationError
from app.routes.helpers import form_to_dict
from app.security import login_required, safe_next

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("main.dashboard"))
    services = get_services()
    values, errors = {}, {}
    if request.method == "POST":
        try:
            user_id = services.auth.register(form_to_dict(request.form))
        except ValidationError as exc:
            errors, values = exc.errors, exc.values
            flash("Some details need fixing. Check the highlighted fields.", "error")
        else:
            current_app.logger.info("Registered apprentice user_id=%s", user_id)
            flash("Account created. Log in to start your training log.", "success")
            return redirect(url_for("auth.login"))
    mentor_options = [(m["id"], m["name"]) for m in services.users.list_by_role("mentor")]
    return render_template(
        "auth/register.html", mentor_options=mentor_options, values=values, errors=errors
    )


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("main.dashboard"))
    services = get_services()
    values, errors = {}, {}
    if request.method == "POST":
        try:
            user = services.auth.authenticate(form_to_dict(request.form))
        except ValidationError as exc:
            errors, values = exc.errors, exc.values
        except AuthError as exc:
            current_app.logger.warning("Failed login for email=%s", request.form.get("email", "")[:120])
            values = {"email": request.form.get("email", "")}
            flash(str(exc), "error")
        else:
            session.clear()  # prevents session fixation
            session["user_id"] = user["id"]
            current_app.logger.info("Login user_id=%s role=%s", user["id"], user["role"])
            flash(f"Welcome back, {user['name'].split()[0]}.", "success")
            return redirect(safe_next(request.args.get("next")))
    return render_template("auth/login.html", values=values, errors=errors)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    current_app.logger.info("Logout user_id=%s", g.user["id"])
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
