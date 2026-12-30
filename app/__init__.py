"""Apprentice Buddy application factory."""
import os

import click
from flask import Flask, g, render_template, session

from app.config import Config
from app.db import close_db, get_db, init_db
from app.errors import NotFound, PermissionDenied
from app.logging_config import configure_logging
from app.repositories.user_repository import UserRepository
from app.security import csrf_token, verify_csrf


def create_app(overrides=None):
    """Build and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)
    configure_logging(app)

    if app.config["DATABASE"] != ":memory:":
        os.makedirs(os.path.dirname(os.path.abspath(app.config["DATABASE"])), exist_ok=True)

    app.teardown_appcontext(close_db)
    app.before_request(_load_user)
    app.before_request(verify_csrf)
    app.after_request(_security_headers)
    app.jinja_env.globals["csrf_token"] = csrf_token  # also visible inside imported macros

    from app.routes import admin, auth, logs, main, mentor
    for module in (auth, main, logs, mentor, admin):
        app.register_blueprint(module.bp)

    app.jinja_env.filters["zip_pairs"] = lambda items: [(item, item.capitalize() if item.islower() else item) for item in items]
    app.jinja_env.filters["mentor_pairs"] = lambda mentors: [(m["id"], m["name"]) for m in mentors]
    _register_error_handlers(app)
    _register_cli(app)

    with app.app_context():
        init_db()
        if app.config["AUTO_SEED"] and UserRepository(get_db()).count() == 0:
            from app.seed import seed_database
            seed_database(get_db())
            app.logger.info("Database seeded with demonstration data")
    return app


def _load_user():
    user_id = session.get("user_id")
    g.user = UserRepository(get_db()).get_by_id(user_id) if user_id else None
    if user_id and g.user is None:
        session.clear()  # account was deleted while logged in


def _security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    return response


def _register_error_handlers(app):
    @app.errorhandler(NotFound)
    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(PermissionDenied)
    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(400)
    def bad_request(_error):
        return render_template("errors/400.html"), 400

    @app.errorhandler(500)
    def server_error(_error):
        # Flask has already logged the traceback; the user only sees a safe message.
        return render_template("errors/500.html"), 500


def _register_cli(app):
    @app.cli.command("init-db")
    def init_db_command():
        """Create database tables."""
        init_db()
        click.echo("Database initialised.")

    @app.cli.command("seed")
    def seed_command():
        """Load demonstration data into an empty database."""
        from app.seed import seed_database
        if UserRepository(get_db()).count():
            click.echo("Database already has data; nothing seeded.")
            return
        seed_database(get_db())
        click.echo("Demonstration data loaded.")
