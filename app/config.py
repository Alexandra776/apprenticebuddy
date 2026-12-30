"""Application configuration, read from environment variables with safe defaults."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    """Default settings. Override with environment variables in production."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    DATABASE = os.environ.get("DATABASE_PATH", str(BASE_DIR / "instance" / "apprenticebuddy.db"))
    LOG_DIR = os.environ.get("LOG_DIR", str(BASE_DIR / "logs"))
    LOG_TO_FILE = os.environ.get("LOG_TO_FILE", "1") == "1"
    AUTO_SEED = os.environ.get("AUTO_SEED", "1") == "1"
    OTJ_TARGET_HOURS = float(os.environ.get("OTJ_TARGET_HOURS", "120"))
    PAGE_SIZE = 8
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
