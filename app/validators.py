"""Pure validation functions.

Each function takes a plain dict of submitted values and returns
``(cleaned, errors)``. They have no Flask or database dependencies, which keeps
them easy to unit test and reuse (Single Responsibility Principle).
"""
import re
from datetime import date, timedelta

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ACTIVITY_TYPES = (
    "Study",
    "Workshop",
    "Mentoring",
    "Research",
    "Project work",
    "Shadowing",
    "Assessment prep",
)
ROLES = ("apprentice", "mentor", "admin")
MAX_ENTRY_AGE_DAYS = 365


def _text(data, key):
    return (data.get(key) or "").strip()


def to_int(value):
    """Convert a value to int, returning None when that is not possible."""
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _parse_date(raw, today, label, errors, key, max_age_days=None):
    """Parse an ISO date and apply the 'not in the future' rule."""
    try:
        parsed = date.fromisoformat(raw)
    except ValueError:
        errors[key] = f"Enter a valid {label} date."
        return None
    if parsed > today:
        errors[key] = f"The {label} date cannot be in the future."
        return None
    if max_age_days and parsed < today - timedelta(days=max_age_days):
        errors[key] = f"The {label} date cannot be more than {max_age_days} days ago."
        return None
    return parsed


def validate_registration(data, valid_mentor_ids):
    """Validate the public registration form."""
    errors = {}
    name = _text(data, "name")
    email = _text(data, "email").lower()
    password = data.get("password") or ""
    confirm = data.get("confirm_password") or ""
    mentor_raw = _text(data, "mentor_id")

    if not 2 <= len(name) <= 80:
        errors["name"] = "Enter your name (2 to 80 characters)."
    if len(email) > 120 or not EMAIL_RE.match(email):
        errors["email"] = "Enter a valid email address."
    if not 8 <= len(password) <= 128:
        errors["password"] = "Use a password of 8 to 128 characters."
    elif not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
        errors["password"] = "Include at least one letter and one number."
    if "password" not in errors and password != confirm:
        errors["confirm_password"] = "The passwords do not match."

    mentor_id = None
    if mentor_raw:
        mentor_id = to_int(mentor_raw)
        if mentor_id not in valid_mentor_ids:
            errors["mentor_id"] = "Choose a mentor from the list."
            mentor_id = None

    cleaned = {"name": name, "email": email, "password": password, "mentor_id": mentor_id}
    return cleaned, errors


def validate_login(data):
    """Validate that both login fields were supplied."""
    errors = {}
    email = _text(data, "email").lower()
    password = data.get("password") or ""
    if not email:
        errors["email"] = "Enter your email address."
    if not password:
        errors["password"] = "Enter your password."
    return {"email": email, "password": password}, errors


def validate_log_entry(data, valid_ksb_ids, today=None):
    """Validate a training log entry."""
    today = today or date.today()
    errors = {}

    entry_date = _parse_date(
        _text(data, "entry_date"), today, "activity", errors, "entry_date", MAX_ENTRY_AGE_DAYS
    )

    hours = None
    try:
        hours = round(float(_text(data, "hours")), 2)
        if not 0.25 <= hours <= 12:
            errors["hours"] = "Hours must be between 0.25 and 12."
    except ValueError:
        errors["hours"] = "Enter the hours as a number, for example 1.5."

    activity_type = _text(data, "activity_type")
    if activity_type not in ACTIVITY_TYPES:
        errors["activity_type"] = "Choose an activity type from the list."

    description = _text(data, "description")
    if not 5 <= len(description) <= 500:
        errors["description"] = "Describe what you did in 5 to 500 characters."

    raw_ids = data.get("ksb_ids") or []
    ksb_ids = []
    for raw in raw_ids:
        ksb_id = to_int(raw)
        if ksb_id is None or ksb_id not in valid_ksb_ids:
            errors["ksb_ids"] = "One of the selected KSBs is not valid."
            break
        if ksb_id not in ksb_ids:
            ksb_ids.append(ksb_id)
    if not ksb_ids and "ksb_ids" not in errors:
        errors["ksb_ids"] = "Select at least one KSB this activity supports."

    cleaned = {
        "entry_date": entry_date.isoformat() if entry_date else "",
        "hours": hours,
        "activity_type": activity_type,
        "description": description,
        "ksb_ids": ksb_ids,
    }
    return cleaned, errors


def validate_review(data, today=None):
    """Validate a mentor review."""
    today = today or date.today()
    errors = {}
    review_date = _parse_date(_text(data, "review_date"), today, "review", errors, "review_date")

    rating = to_int(_text(data, "rating"))
    if rating is None or not 1 <= rating <= 5:
        errors["rating"] = "Choose a rating from 1 to 5."

    comments = _text(data, "comments")
    if not 10 <= len(comments) <= 1000:
        errors["comments"] = "Write 10 to 1000 characters of feedback."

    cleaned = {
        "review_date": review_date.isoformat() if review_date else "",
        "rating": rating,
        "comments": comments,
    }
    return cleaned, errors


def validate_user_update(data, valid_mentor_ids):
    """Validate the admin edit-user form."""
    errors = {}
    name = _text(data, "name")
    role = _text(data, "role")
    mentor_raw = _text(data, "mentor_id")

    if not 2 <= len(name) <= 80:
        errors["name"] = "Enter a name (2 to 80 characters)."
    if role not in ROLES:
        errors["role"] = "Choose a valid role."

    mentor_id = None
    if mentor_raw:
        mentor_id = to_int(mentor_raw)
        if mentor_id not in valid_mentor_ids:
            errors["mentor_id"] = "Choose a mentor from the list."
            mentor_id = None
    if role != "apprentice":
        mentor_id = None  # only apprentices have mentors

    return {"name": name, "role": role, "mentor_id": mentor_id}, errors
