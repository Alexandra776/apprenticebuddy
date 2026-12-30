"""Registration and login rules."""
import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from app.errors import AuthError, ValidationError
from app.validators import validate_login, validate_registration

# A real hash used to keep login timing similar when the email is unknown.
_DUMMY_HASH = generate_password_hash("not-a-real-password")


class AuthService:
    """Create accounts and check credentials."""

    def __init__(self, users):
        self.users = users

    def register(self, data):
        """Create an apprentice account and return the new user id."""
        mentor_ids = {mentor["id"] for mentor in self.users.list_by_role("mentor")}
        cleaned, errors = validate_registration(data, mentor_ids)
        if not errors and self.users.get_by_email(cleaned["email"]):
            errors["email"] = "An account with this email already exists."
        if errors:
            safe_values = {key: data.get(key, "") for key in ("name", "email", "mentor_id")}
            raise ValidationError(errors, safe_values)
        try:
            return self.users.create(
                cleaned["name"],
                cleaned["email"],
                generate_password_hash(cleaned["password"]),
                "apprentice",
                cleaned["mentor_id"],
            )
        except sqlite3.IntegrityError:  # two sign-ups racing for one email
            raise ValidationError(
                {"email": "An account with this email already exists."},
                {"name": cleaned["name"], "email": cleaned["email"]},
            )

    def authenticate(self, data):
        """Return the user row for valid credentials, otherwise raise AuthError."""
        cleaned, errors = validate_login(data)
        if errors:
            raise ValidationError(errors, {"email": cleaned["email"]})
        user = self.users.get_by_email(cleaned["email"])
        stored_hash = user["password_hash"] if user else _DUMMY_HASH
        if not check_password_hash(stored_hash, cleaned["password"]) or user is None:
            raise AuthError("Email or password is incorrect.")
        return user
