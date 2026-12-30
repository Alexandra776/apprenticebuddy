"""Dashboards, KSB library and the apprentice's reviews page."""
from flask import Blueprint, g, redirect, render_template, url_for

from app.container import get_services
from app.security import login_required, role_required

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return redirect(url_for("main.dashboard" if g.user else "auth.login"))


@bp.route("/dashboard")
@login_required
def dashboard():
    services = get_services()
    role = g.user["role"]
    if role == "mentor":
        return render_template(
            "dashboard_mentor.html", summary=services.dashboard.mentor_summary(g.user["id"])
        )
    if role == "admin":
        return render_template("dashboard_admin.html", summary=services.dashboard.admin_summary())
    return render_template(
        "dashboard_apprentice.html", summary=services.dashboard.apprentice_summary(g.user["id"])
    )


@bp.route("/ksbs")
@login_required
def ksb_library():
    return render_template("ksbs.html", ksbs=get_services().ksbs.list_all())


@bp.route("/reviews")
@role_required("apprentice")
def my_reviews():
    reviews = get_services().reviews.for_apprentice(g.user["id"])
    return render_template("reviews.html", reviews=reviews)
