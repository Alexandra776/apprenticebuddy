"""Administrator rules for managing user accounts."""
from app.errors import NotFound, ValidationError
from app.validators import validate_user_update


class AdminService:
    """List, edit and delete users while protecting the last administrator."""

    def __init__(self, users):
        self.users = users

    def list_users(self):
        return self.users.list_all()

    def mentor_options(self):
        return self.users.list_by_role("mentor")

    def get_user(self, user_id):
        user = self.users.get_by_id(user_id)
        if user is None:
            raise NotFound("User not found.")
        return user

    def update_user(self, actor, user_id, data):
        target = self.get_user(user_id)
        mentor_ids = {m["id"] for m in self.mentor_options()}
        cleaned, errors = validate_user_update(data, mentor_ids)

        if not errors:
            demoting_admin = target["role"] == "admin" and cleaned["role"] != "admin"
            if demoting_admin and target["id"] == actor["id"]:
                errors["role"] = "You cannot remove your own admin access."
            elif demoting_admin and self.users.count_by_role("admin") <= 1:
                errors["role"] = "At least one admin must remain."
        if errors:
            raise ValidationError(errors, data)
        self.users.update(target["id"], cleaned["name"], cleaned["role"], cleaned["mentor_id"])

    def delete_user(self, actor, user_id):
        target = self.get_user(user_id)
        if target["id"] == actor["id"]:
            raise ValidationError({"user": "You cannot delete your own account."})
        if target["role"] == "admin" and self.users.count_by_role("admin") <= 1:
            raise ValidationError({"user": "At least one admin must remain."})
        self.users.delete(target["id"])
