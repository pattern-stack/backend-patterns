"""Custom exceptions for authentication feature.

This module defines custom exceptions for authentication-related errors,
replacing fragile string-matching error handling with type-safe exception handling.
"""


class AuthError(Exception):
    """Base exception for authentication errors.

    All authentication-related exceptions inherit from this class,
    allowing for catch-all error handling when needed.
    """


class EmailAlreadyRegisteredError(AuthError):
    """Raised when attempting to register with an existing email.

    This exception is raised during user registration when the provided
    email address is already associated with an existing account.
    """

    def __init__(self, email: str | None = None) -> None:
        """Initialize with optional email context.

        Args:
            email: The email address that is already registered
        """
        self.email = email
        message = "Email already registered"
        if email:
            message = f"Email already registered: {email}"
        super().__init__(message)


class WeakPasswordError(AuthError):
    """Raised when password doesn't meet strength requirements.

    This exception is raised during registration or password change
    when the provided password fails strength validation checks.
    """

    def __init__(self, errors: list[str]) -> None:
        """Initialize with validation errors.

        Args:
            errors: List of password validation error messages
        """
        self.errors = errors
        super().__init__(f"Password too weak: {', '.join(errors)}")


class InvalidTokenError(AuthError):
    """Raised when a token is invalid or expired.

    This is a base exception for token-related errors.
    More specific token errors should inherit from this class.
    """


class InvalidRefreshTokenError(InvalidTokenError):
    """Raised when refresh token is invalid.

    This exception is raised when attempting to refresh access tokens
    with an invalid, expired, or malformed refresh token.
    """

    def __init__(self, reason: str = "Invalid or expired refresh token") -> None:
        """Initialize with specific reason.

        Args:
            reason: Specific reason for token invalidity
        """
        self.reason = reason
        super().__init__(reason)
