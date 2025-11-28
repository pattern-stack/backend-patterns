"""Tests for auth schemas."""

from uuid import uuid4

import pytest
from pydantic import ValidationError

from pattern_stack.features.auth.schemas import (
    AuthResult,
    LoginRequest,
    RefreshRequest,
    RefreshResult,
    RegisterRequest,
    TokenResponse,
)
from pattern_stack.features.auth.schemas.output import UserInfo


@pytest.mark.unit
class TestLoginRequestSchema:
    """Tests for LoginRequest schema."""

    def test_valid_login_request(self) -> None:
        """LoginRequest should accept valid data."""
        req = LoginRequest(email="user@example.com", password="secret123")
        assert req.email == "user@example.com"
        assert req.password == "secret123"

    def test_login_request_requires_email(self) -> None:
        """LoginRequest should require email."""
        with pytest.raises(ValidationError) as exc_info:
            LoginRequest(password="secret123")  # type: ignore
        assert "email" in str(exc_info.value)

    def test_login_request_requires_password(self) -> None:
        """LoginRequest should require password."""
        with pytest.raises(ValidationError) as exc_info:
            LoginRequest(email="user@example.com")  # type: ignore
        assert "password" in str(exc_info.value)

    def test_login_request_validates_email_format(self) -> None:
        """LoginRequest should validate email format."""
        with pytest.raises(ValidationError):
            LoginRequest(email="invalid-email", password="secret123")

    def test_login_request_password_max_length(self) -> None:
        """LoginRequest should enforce password max length."""
        with pytest.raises(ValidationError):
            LoginRequest(email="user@example.com", password="x" * 129)


@pytest.mark.unit
class TestRegisterRequestSchema:
    """Tests for RegisterRequest schema."""

    def test_valid_register_request(self) -> None:
        """RegisterRequest should accept valid data."""
        req = RegisterRequest(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            password="securepassword123",
        )
        assert req.first_name == "John"
        assert req.last_name == "Doe"
        assert req.email == "john@example.com"
        assert req.password == "securepassword123"

    def test_register_request_requires_all_fields(self) -> None:
        """RegisterRequest should require all fields."""
        # Missing first_name
        with pytest.raises(ValidationError):
            RegisterRequest(
                last_name="Doe",
                email="john@example.com",
                password="securepassword123",
            )  # type: ignore

    def test_register_request_password_min_length(self) -> None:
        """RegisterRequest should enforce 8 char password minimum."""
        with pytest.raises(ValidationError):
            RegisterRequest(
                first_name="John",
                last_name="Doe",
                email="john@example.com",
                password="short",  # Only 5 chars
            )

    def test_register_request_validates_email(self) -> None:
        """RegisterRequest should validate email format."""
        with pytest.raises(ValidationError):
            RegisterRequest(
                first_name="John",
                last_name="Doe",
                email="invalid-email",
                password="securepassword123",
            )


@pytest.mark.unit
class TestRefreshRequestSchema:
    """Tests for RefreshRequest schema."""

    def test_valid_refresh_request(self) -> None:
        """RefreshRequest should accept valid data."""
        req = RefreshRequest(refresh_token="some.jwt.token")
        assert req.refresh_token == "some.jwt.token"

    def test_refresh_request_requires_token(self) -> None:
        """RefreshRequest should require refresh_token."""
        with pytest.raises(ValidationError):
            RefreshRequest()  # type: ignore


@pytest.mark.unit
class TestUserInfoSchema:
    """Tests for UserInfo schema."""

    def test_valid_user_info(self) -> None:
        """UserInfo should accept valid data."""
        user_id = uuid4()
        info = UserInfo(
            id=user_id,
            reference_number="USR-2025-ABC123",
            first_name="John",
            last_name="Doe",
            display_name="John Doe",
            email="john@example.com",
        )
        assert info.id == user_id
        assert info.full_name == "John Doe"

    def test_user_info_full_name_computed(self) -> None:
        """UserInfo.full_name should be computed from first/last name."""
        info = UserInfo(
            id=uuid4(),
            reference_number="USR-2025-XYZ789",
            first_name="Jane",
            last_name="Smith",
            display_name="Jane S.",
            email="jane@example.com",
        )
        assert info.full_name == "Jane Smith"


@pytest.mark.unit
class TestTokenResponseSchema:
    """Tests for TokenResponse schema."""

    def test_valid_token_response(self) -> None:
        """TokenResponse should accept valid data."""
        user_info = UserInfo(
            id=uuid4(),
            reference_number="USR-2025-ABC123",
            first_name="John",
            last_name="Doe",
            display_name="John Doe",
            email="john@example.com",
        )
        response = TokenResponse(
            user=user_info,
            access_token="access.jwt.token",
            refresh_token="refresh.jwt.token",
        )
        assert response.user == user_info
        assert response.access_token == "access.jwt.token"
        assert response.token_type == "bearer"

    def test_token_response_default_token_type(self) -> None:
        """TokenResponse should default token_type to 'bearer'."""
        response = TokenResponse(
            user=UserInfo(
                id=uuid4(),
                reference_number="USR-2025-ABC123",
                first_name="John",
                last_name="Doe",
                display_name="John Doe",
                email="john@example.com",
            ),
            access_token="access.jwt.token",
            refresh_token="refresh.jwt.token",
        )
        assert response.token_type == "bearer"


@pytest.mark.unit
class TestRefreshResultSchema:
    """Tests for RefreshResult schema."""

    def test_valid_refresh_result(self) -> None:
        """RefreshResult should accept valid data."""
        result = RefreshResult(access_token="new.access.token")
        assert result.access_token == "new.access.token"
        assert result.token_type == "bearer"


@pytest.mark.unit
class TestAuthResultSchema:
    """Tests for AuthResult schema."""

    def test_valid_auth_result(self) -> None:
        """AuthResult should accept valid data."""
        user_id = uuid4()
        result = AuthResult(
            user_id=user_id,
            user_email="john@example.com",
            user_first_name="John",
            user_last_name="Doe",
            user_display_name="John Doe",
            user_reference_number="USR-2025-ABC123",
            access_token="access.jwt.token",
            refresh_token="refresh.jwt.token",
        )
        assert result.user_id == user_id
        assert result.user_email == "john@example.com"

    def test_auth_result_to_token_response(self) -> None:
        """AuthResult.to_token_response() should convert to TokenResponse."""
        user_id = uuid4()
        result = AuthResult(
            user_id=user_id,
            user_email="john@example.com",
            user_first_name="John",
            user_last_name="Doe",
            user_display_name="John Doe",
            user_reference_number="USR-2025-ABC123",
            access_token="access.jwt.token",
            refresh_token="refresh.jwt.token",
        )

        response = result.to_token_response()

        assert isinstance(response, TokenResponse)
        assert response.user.id == user_id
        assert response.user.email == "john@example.com"
        assert response.user.first_name == "John"
        assert response.user.last_name == "Doe"
        assert response.access_token == "access.jwt.token"
        assert response.refresh_token == "refresh.jwt.token"
