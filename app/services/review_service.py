"""Rules for mentor reviews and mentor access to mentees."""
from app.errors import NotFound, PermissionDenied, ValidationError
from app.validators import validate_review


class ReviewService:
    """Let mentors review their own mentees only."""

    def __init__(self, reviews, users):
        self.reviews = reviews
        self.users = users

    def get_mentee(self, mentor, apprentice_id):
        """Return the apprentice if they are assigned to this mentor."""
        apprentice = self.users.get_by_id(apprentice_id)
        if apprentice is None or apprentice["role"] != "apprentice":
            raise NotFound("Apprentice not found.")
        if apprentice["mentor_id"] != mentor["id"]:
            raise PermissionDenied("This apprentice is not assigned to you.")
        return apprentice

    def add(self, mentor, apprentice_id, data):
        self.get_mentee(mentor, apprentice_id)
        cleaned, errors = validate_review(data)
        if errors:
            raise ValidationError(errors, data)
        return self.reviews.create(apprentice_id, mentor["id"], cleaned)

    def for_apprentice(self, apprentice_id):
        return self.reviews.list_for_apprentice(apprentice_id)
