"""Mentor views: mentee overview and writing reviews."""
from datetime import date

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for

from app.container import get_services
from app.errors import ValidationError
from app.routes.helpers import form_to_dict, page_number
from app.security import role_required

bp = Blueprint("mentor", __name__, url_prefix="/mentor")


@bp.route("/mentees/<int:apprentice_id>")
@role_required("mentor")
def mentee(apprentice_id):
    services = get_services()
    apprentice = services.reviews.get_mentee(g.user, apprentice_id)
    result = services.logs.search(apprentice_id, request.args, page_number(request.args))
    return render_template(
        "mentor/mentee.html",
        apprentice=apprentice,
        summary=services.dashboard.apprentice_summary(apprentice_id),
        reviews=services.reviews.for_apprentice(apprentice_id),
        result=result,
    )


@bp.route("/mentees/<int:apprentice_id>/review", methods=["GET", "POST"])
@role_required("mentor")
def review(apprentice_id):
    services = get_services()
    apprentice = services.reviews.get_mentee(g.user, apprentice_id)
    values, errors = {"review_date": date.today().isoformat()}, {}
    if request.method == "POST":
        try:
            review_id = services.reviews.add(g.user, apprentice_id, form_to_dict(request.form))
        except ValidationError as exc:
            errors, values = exc.errors, exc.values
            flash("The review was not saved. Check the highlighted fields.", "error")
        else:
            current_app.logger.info("Review created id=%s mentor_id=%s", review_id, g.user["id"])
            flash("Review saved.", "success")
            return redirect(url_for("mentor.mentee", apprentice_id=apprentice_id))
    return render_template(
        "mentor/review_form.html", apprentice=apprentice, values=values, errors=errors,
        today=date.today().isoformat(),
    )
