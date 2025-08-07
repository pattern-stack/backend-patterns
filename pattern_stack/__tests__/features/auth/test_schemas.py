"""Tests for authentication schemas."""

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from pattern_stack.features.auth.schemas import (
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    RefreshRequest,
    RefreshResponse,
    TokenPair,
    TokenPayload,
    TokenResponse,
)


@pytest.mark.unit
class TestLoginRequest:
    """Test LoginRequest schema validation."""

    def test_valid_login_request(self) -> None:
        """Test valid login request creation."""
        data = LoginRequest(
            email="USER@EXAMPLE.COM",
            password="SecurePassword123!",
            remember_me=True,
        )
        assert data.email == "user@example.com"  # Should be lowercased
        assert data.password == "SecurePassword123!"
        assert data.remember_me is True

    def test_login_request_defaults(self) -> None:
        """Test login request default values."""
        data = LoginRequest(
            email="test@example.com",
            password="password",
        )
        assert data.remember_me is False

    def test_invalid_email_format(self) -> None:
        """Test that invalid email format raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            LoginRequest(
                email="invalid-email",
                password="password",
            )
        errors = exc_info.value.errors()
        assert any(error["type"] == "value_error" for error in errors)

    def test_empty_password(self) -> None:
        """Test that empty password raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            LoginRequest(
                email="test@example.com",
                password="",
            )
        errors = exc_info.value.errors()
        assert any(error["loc"] == ("password",) for error in errors)

    def test_email_normalization(self) -> None:
        """Test that email is normalized to lowercase."""
        data = LoginRequest(
            email="TeSt@ExAmPlE.CoM",
            password="password",
        )
        assert data.email == "test@example.com"


@pytest.mark.unit
class TestRefreshRequest:
    """Test RefreshRequest schema validation."""

    def test_valid_refresh_request(self) -> None:
        """Test valid refresh request creation."""
        data = RefreshRequest(refresh_token="valid.jwt.token")
        assert data.refresh_token == "valid.jwt.token"

    def test_empty_refresh_token(self) -> None:
        """Test that empty refresh token raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            RefreshRequest(refresh_token="")
        errors = exc_info.value.errors()
        assert any(error["loc"] == ("refresh_token",) for error in errors)


@pytest.mark.unit
class TestLogoutRequest:
    """Test LogoutRequest schema validation."""

    def test_valid_logout_request(self) -> None:
        """Test valid logout request creation."""
        data = LogoutRequest(
            token="valid.jwt.token",
            everywhere=True,
        )
        assert data.token == "valid.jwt.token"
        assert data.everywhere is True

    def test_logout_request_defaults(self) -> None:
        """Test logout request default values."""
        data = LogoutRequest(token="valid.jwt.token")
        assert data.everywhere is False

    def test_empty_token(self) -> None:
        """Test that empty token raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            LogoutRequest(token="")
        errors = exc_info.value.errors()
        assert any(error["loc"] == ("token",) for error in errors)


@pytest.mark.unit
class TestTokenResponse:
    """Test TokenResponse schema validation."""

    def test_valid_token_response(self) -> None:
        """Test valid token response creation."""
        now = datetime.now(UTC)
        exp = now + timedelta(hours=1)
        data = TokenResponse(
            token="access.jwt.token",
            expires_at=exp,
            token_type="bearer",
        )
        assert data.token == "access.jwt.token"
        assert data.token_type == "bearer"
        assert data.expires_at == exp

    def test_token_response_defaults(self) -> None:
        """Test token response default values."""
        now = datetime.now(UTC)
        exp = now + timedelta(hours=1)
        data = TokenResponse(
            token="access.jwt.token",
            expires_at=exp,
        )
        assert data.token_type == "bearer"


@pytest.mark.unit
class TestLoginResponse:
    """Test LoginResponse schema validation."""

    def test_valid_login_response(self) -> None:
        """Test valid login response creation."""
        data = LoginResponse(
            access_token="access.jwt.token",
            refresh_token="refresh.jwt.token",
            token_type="Bearer",
            expires_in=3600,
        )
        assert data.access_token == "access.jwt.token"
        assert data.refresh_token == "refresh.jwt.token"
        assert data.token_type == "Bearer"
        assert data.expires_in == 3600


@pytest.mark.unit
class TestRefreshResponse:
    """Test RefreshResponse schema validation."""

    def test_valid_refresh_response(self) -> None:
        """Test valid refresh response creation."""
        data = RefreshResponse(
            access_token="new.access.token",
            expires_in=3600,
            refresh_token="new.refresh.token",
        )
        assert data.access_token == "new.access.token"
        assert data.expires_in == 3600
        assert data.refresh_token == "new.refresh.token"


@pytest.mark.unit
class TestTokenPayload:
    """Test TokenPayload schema validation."""

    def test_valid_token_payload(self) -> None:
        """Test valid token payload creation."""
        now = datetime.now(UTC)
        exp = now + timedelta(minutes=30)
        
        data = TokenPayload(
            sub="user-uuid",
            exp=exp,
            iat=now,
            jti="token-jti",
            type="access",
        )
        assert data.sub == "user-uuid"
        assert data.exp == exp
        assert data.iat == now
        assert data.jti == "token-jti"
        assert data.type == "access"

    def test_token_payload_no_defaults(self) -> None:
        """Test that token payload has no default for type."""
        now = datetime.now(UTC)
        exp = now + timedelta(minutes=30)
        
        # Type is required, not defaulted
        data = TokenPayload(
            sub="user-uuid",
            exp=exp,
            iat=now,
            jti="token-jti",
            type="refresh",  # Must specify type
        )
        assert data.type == "refresh"

    def test_expired_token_payload(self) -> None:
        """Test that expired token payload can still be created."""
        now = datetime.now(UTC)
        exp = now - timedelta(minutes=30)  # Expired
        
        # Should not raise error during creation
        data = TokenPayload(
            sub="user-uuid",
            exp=exp,
            iat=now,
            jti="token-jti",
            type="access",  # Type is required
        )
        assert data.exp < now  # Verify it's expired
        assert data.is_expired  # Use property to check


@pytest.mark.unit
class TestTokenPair:
    """Test TokenPair schema validation."""

    def test_valid_token_pair(self) -> None:
        """Test valid token pair creation."""
        now = datetime.now(UTC)
        access_exp = now + timedelta(minutes=30)
        refresh_exp = now + timedelta(days=7)
        
        data = TokenPair(
            access_token="access.jwt.token",
            refresh_token="refresh.jwt.token",
            access_expires_at=access_exp,
            refresh_expires_at=refresh_exp,
        )
        assert data.access_token == "access.jwt.token"
        assert data.refresh_token == "refresh.jwt.token"
        assert data.access_expires_at == access_exp
        assert data.refresh_expires_at == refresh_exp

    def test_token_pair_with_expired_tokens(self) -> None:
        """Test token pair with expired timestamps."""
        now = datetime.now(UTC)
        access_exp = now - timedelta(minutes=30)  # Expired
        refresh_exp = now - timedelta(days=1)  # Expired
        
        # Should not raise error
        data = TokenPair(
            access_token="access.jwt.token",
            refresh_token="refresh.jwt.token",
            access_expires_at=access_exp,
            refresh_expires_at=refresh_exp,
        )
        assert data.access_expires_at < now
        assert data.refresh_expires_at < now