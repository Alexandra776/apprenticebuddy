"""Administrator: manage user accounts."""
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for

from app.container import get_services
from app.errors import ValidationError
from app.routes.helpers import form_to_dict
from app.security import role_required
from app.validators import ROLES

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/users")
@role_required("admin")
def users():
    return render_template("admin/users.html", users=get_services().admin.list_users())


@bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def edit_user(user_id):
    services = get_services()
    target = services.admin.get_user(user_id)
    values, errors = dict(target), {}
    if request.method == "POST":
        try:
            services.admin.update_user(g.user, user_id, form_to_dict(request.form))
        except ValidationError as exc:
            errors, values = exc.errors, dict(target, **exc.values)
            flash("Changes were not saved. Check the highlighted fields.", "error")
        else:
            current_app.logger.info("Admin %s updated user_id=%s", g.user["id"], user_id)
            flash("User updated.", "success")
            return redirect(url_for("admin.users"))
    return render_template(
        "admin/user_form.html", target=target, values=values, errors=errors,
        roles=ROLES, mentors=services.admin.mentor_options(),
    )


@bp.route("/users/<int:user_id>/delete", methods=["POST"])
@role_required("admin")
def delete_user(user_id):
    try:
        get_services().admin.delete_user(g.user, user_id)
    except ValidationError as exc:
        flash(next(iter(exc.errors.values())), "error")
    else:
        current_app.logger.info("Admin %s deleted user_id=%s", g.user["id"], user_id)
        flash("User deleted.", "success")
    return redirect(url_for("admin.users"))
