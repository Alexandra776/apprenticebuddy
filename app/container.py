"""Wires repositories into services for the current request."""
from types import SimpleNamespace

from flask import current_app, g

from app.db import get_db
from app.repositories.ksb_repository import KsbRepository
from app.repositories.log_repository import LogRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.user_repository import UserRepository
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.services.dashboard_service import DashboardService
from app.services.log_service import LogService
from app.services.review_service import ReviewService


def get_services():
    """Return this request's services (built once per request)."""
    if "services" not in g:
        db = get_db()
        users, ksbs = UserRepository(db), KsbRepository(db)
        logs, reviews = LogRepository(db), ReviewRepository(db)
        config = current_app.config
        g.services = SimpleNamespace(
            users=users,
            ksbs=ksbs,
            auth=AuthService(users),
            logs=LogService(logs, ksbs, users, config["PAGE_SIZE"]),
            reviews=ReviewService(reviews, users),
            admin=AdminService(users),
            dashboard=DashboardService(users, logs, ksbs, reviews, config["OTJ_TARGET_HOURS"]),
        )
    return g.services
