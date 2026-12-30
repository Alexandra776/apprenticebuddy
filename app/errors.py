"""Application-specific exceptions raised by the service layer."""


class AppError(Exception):
    """Base class for expected application errors."""


class ValidationError(AppError):
    """Raised when submitted data fails validation.

    Attributes:
        errors: mapping of field name to a user-facing message.
        values: the (non-sensitive) submitted values, used to refill the form.
    """

    def __init__(self, errors, values=None):
        super().__init__("Validation failed")
        self.errors = errors
        self.values = values or {}


class AuthError(AppError):
    """Raised when login credentials are wrong."""


class PermissionDenied(AppError):
    """Raised when a user tries to act on data they do not own."""


class NotFound(AppError):
    """Raised when a requested record does not exist."""
