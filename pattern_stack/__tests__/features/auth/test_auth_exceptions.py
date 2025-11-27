"""Tests for authentication custom exceptions."""

import pytest

from pattern_stack.features.auth.exceptions import (
    AuthError,
    EmailAlreadyRegisteredError,
    InvalidRefreshTokenError,
    InvalidTokenError,
    WeakPasswordError,
)


@pytest.mark.unit
class TestAuthError:
    """Test base AuthError exception."""

    def test_auth_error_is_exception(self) -> None:
        """AuthError should inherit from Exception."""
        error = AuthError("test error")
        assert isinstance(error, Exception)

    def test_auth_error_message(self) -> None:
        """AuthError should preserve message."""
        error = AuthError("custom message")
        assert str(error) == "custom message"


@pytest.mark.unit
class TestEmailAlreadyRegisteredError:
    """Test EmailAlreadyRegisteredError exception."""

    def test_inherits_from_auth_error(self) -> None:
        """EmailAlreadyRegisteredError should inherit from AuthError."""
        error = EmailAlreadyRegisteredError()
        assert isinstance(error, AuthError)

    def test_default_message(self) -> None:
        """EmailAlreadyRegisteredError should have default message."""
        error = EmailAlreadyRegisteredError()
        assert str(error) == "Email already registered"

    def test_message_with_email(self) -> None:
        """EmailAlreadyRegisteredError should include email in message."""
        error = EmailAlreadyRegisteredError(email="test@example.com")
        assert str(error) == "Email already registered: test@example.com"
        assert error.email == "test@example.com"

    def test_email_attribute(self) -> None:
        """EmailAlreadyRegisteredError should store email attribute."""
        error = EmailAlreadyRegisteredError(email="user@domain.com")
        assert error.email == "user@domain.com"


@pytest.mark.unit
class TestWeakPasswordError:
    """Test WeakPasswordError exception."""

    def test_inherits_from_auth_error(self) -> None:
        """WeakPasswordError should inherit from AuthError."""
        error = WeakPasswordError(errors=["Too short"])
        assert isinstance(error, AuthError)

    def test_single_error_message(self) -> None:
        """WeakPasswordError should format single error."""
        error = WeakPasswordError(errors=["Too short"])
        assert str(error) == "Password too weak: Too short"

    def test_multiple_errors_message(self) -> None:
        """WeakPasswordError should format multiple errors."""
        errors = ["Too short", "No uppercase letters", "No numbers"]
        error = WeakPasswordError(errors=errors)
        assert (
            str(error)
            == "Password too weak: Too short, No uppercase letters, No numbers"
        )

    def test_errors_attribute(self) -> None:
        """WeakPasswordError should store errors list."""
        errors = ["Too short", "No special characters"]
        error = WeakPasswordError(errors=errors)
        assert error.errors == errors


@pytest.mark.unit
class TestInvalidTokenError:
    """Test InvalidTokenError exception."""

    def test_inherits_from_auth_error(self) -> None:
        """InvalidTokenError should inherit from AuthError."""
        error = InvalidTokenError("token expired")
        assert isinstance(error, AuthError)

    def test_message(self) -> None:
        """InvalidTokenError should preserve message."""
        error = InvalidTokenError("token malformed")
        assert str(error) == "token malformed"


@pytest.mark.unit
class TestInvalidRefreshTokenError:
    """Test InvalidRefreshTokenError exception."""

    def test_inherits_from_invalid_token_error(self) -> None:
        """InvalidRefreshTokenError should inherit from InvalidTokenError."""
        error = InvalidRefreshTokenError()
        assert isinstance(error, InvalidTokenError)
        assert isinstance(error, AuthError)

    def test_default_message(self) -> None:
        """InvalidRefreshTokenError should have default message."""
        error = InvalidRefreshTokenError()
        assert str(error) == "Invalid or expired refresh token"

    def test_custom_reason(self) -> None:
        """InvalidRefreshTokenError should accept custom reason."""
        error = InvalidRefreshTokenError(reason="Not a refresh token")
        assert str(error) == "Not a refresh token"
        assert error.reason == "Not a refresh token"

    def test_reason_attribute(self) -> None:
        """InvalidRefreshTokenError should store reason attribute."""
        error = InvalidRefreshTokenError(reason="Token revoked")
        assert error.reason == "Token revoked"


@pytest.mark.unit
class TestExceptionHierarchy:
    """Test exception hierarchy and catching."""

    def test_catch_auth_error_base(self) -> None:
        """Should be able to catch all auth errors with AuthError."""
        exceptions = [
            EmailAlreadyRegisteredError(),
            WeakPasswordError(errors=["Too short"]),
            InvalidTokenError("test"),
            InvalidRefreshTokenError(),
        ]

        for exc in exceptions:
            with pytest.raises(AuthError):
                raise exc

    def test_catch_invalid_token_error_variants(self) -> None:
        """Should be able to catch token errors with InvalidTokenError."""
        with pytest.raises(InvalidTokenError):
            raise InvalidRefreshTokenError

    def test_specific_exception_catching(self) -> None:
        """Should be able to catch specific exception types."""
        with pytest.raises(EmailAlreadyRegisteredError):
            raise EmailAlreadyRegisteredError("test@example.com")

        with pytest.raises(WeakPasswordError):
            raise WeakPasswordError(errors=["Too short"])

        with pytest.raises(InvalidRefreshTokenError):
            raise InvalidRefreshTokenError
