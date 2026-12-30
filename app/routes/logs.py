"""Training log: list, create, view, edit, delete and export."""
import csv
import io
from datetime import date

from flask import Blueprint, Response, current_app, flash, g, redirect, render_template, request, url_for

from app.container import get_services
from app.errors import ValidationError
from app.routes.helpers import form_to_dict, page_number
from app.security import role_required
from app.validators import ACTIVITY_TYPES

bp = Blueprint("logs", __name__, url_prefix="/logs")


def _selected(values):
    """KSB ids as strings so the template can tick the right checkboxes."""
    return {str(item) for item in values.get("ksb_ids", [])}


@bp.route("/")
@role_required("apprentice")
def list_logs():
    services = get_services()
    result = services.logs.search(g.user["id"], request.args, page_number(request.args))
    return render_template(
        "logs/list.html", result=result, ksbs=services.logs.ksb_options(), types=ACTIVITY_TYPES
    )


@bp.route("/new", methods=["GET", "POST"])
@role_required("apprentice")
def create():
    services = get_services()
    values, errors = {"entry_date": date.today().isoformat(), "ksb_ids": []}, {}
    if request.method == "POST":
        try:
            entry_id = services.logs.create(g.user, form_to_dict(request.form))
        except ValidationError as exc:
            errors, values = exc.errors, exc.values
            flash("The entry was not saved. Check the highlighted fields.", "error")
        else:
            current_app.logger.info("Log entry created id=%s user_id=%s", entry_id, g.user["id"])
            flash("Entry saved.", "success")
            return redirect(url_for("logs.detail", entry_id=entry_id))
    return render_template(
        "logs/form.html", mode="create", values=values, errors=errors,
        selected=_selected(values), ksbs=services.logs.ksb_options(), types=ACTIVITY_TYPES,
        today=date.today().isoformat(),
    )


@bp.route("/<int:entry_id>")
@role_required("apprentice", "mentor")
def detail(entry_id):
    entry = get_services().logs.get_visible(g.user, entry_id)
    return render_template("logs/detail.html", entry=entry)


@bp.route("/<int:entry_id>/edit", methods=["GET", "POST"])
@role_required("apprentice")
def edit(entry_id):
    services = get_services()
    entry = services.logs.get_owned(g.user, entry_id)
    values = dict(entry, ksb_ids=[k["id"] for k in entry["ksbs"]])
    errors = {}
    if request.method == "POST":
        try:
            services.logs.update(g.user, entry_id, form_to_dict(request.form))
        except ValidationError as exc:
            errors, values = exc.errors, exc.values
            flash("Changes were not saved. Check the highlighted fields.", "error")
        else:
            current_app.logger.info("Log entry updated id=%s user_id=%s", entry_id, g.user["id"])
            flash("Entry updated.", "success")
            return redirect(url_for("logs.detail", entry_id=entry_id))
    return render_template(
        "logs/form.html", mode="edit", entry=entry, values=values, errors=errors,
        selected=_selected(values), ksbs=services.logs.ksb_options(), types=ACTIVITY_TYPES,
        today=date.today().isoformat(),
    )


@bp.route("/<int:entry_id>/delete", methods=["POST"])
@role_required("apprentice")
def delete(entry_id):
    get_services().logs.delete(g.user, entry_id)
    current_app.logger.info("Log entry deleted id=%s user_id=%s", entry_id, g.user["id"])
    flash("Entry deleted.", "success")
    return redirect(url_for("logs.list_logs"))


@bp.route("/export.csv")
@role_required("apprentice")
def export_csv():
    rows = get_services().logs.export_rows(g.user["id"])
    buffer = io.StringIO()
    csv.writer(buffer).writerows(rows)
    current_app.logger.info("CSV export user_id=%s rows=%s", g.user["id"], len(rows) - 1)
    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=training-log.csv"},
    )
