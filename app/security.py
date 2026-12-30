"""Authentication helpers: CSRF protection and access-control decorators."""
import hmac
import secrets
from functools import wraps

from flask import abort, current_app, flash, g, redirect, request, session, url_for


def csrf_token():
    """Return the session's CSRF token, creating one if needed."""
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


def verify_csrf():
    """Reject state-changing requests that lack a valid CSRF token."""
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return
    sent = (request.form.get("csrf_token") or "").encode("utf-8")
    expected = (session.get("_csrf") or "").encode("utf-8")
    if not expected or not hmac.compare_digest(sent, expected):
        current_app.logger.warning("CSRF check failed for %s %s", request.method, request.path)
        abort(400)


def safe_next(target):
    """Allow only same-site relative redirect targets (prevents open redirects)."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return url_for("main.dashboard")


def login_required(view):
    """Redirect anonymous visitors to the login page."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Log in to continue.", "info")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles):
    """Allow only users whose role is in ``roles``; everyone else gets a 403."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if g.user["role"] not in roles:
                current_app.logger.warning(
                    "Access denied user_id=%s role=%s path=%s",
                    g.user["id"], g.user["role"], request.path,
                )
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
