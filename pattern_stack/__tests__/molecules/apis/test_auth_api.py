"""Tests for AuthAPI molecule."""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from pattern_stack.features.auth.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidRefreshTokenError,
    WeakPasswordError,
)
from pattern_stack.features.auth.schemas import (
    AuthResult,
    LoginRequest,
    RefreshResult,
    RegisterRequest,
)
from pattern_stack.features.users import User, UserService
from pattern_stack.molecules.apis.auth import AuthAPI


@pytest.mark.unit
class TestAuthAPIConfiguration:
    """Test AuthAPI configuration."""

    def test_auth_api_creates_default_user_service(self) -> None:
        """AuthAPI should create UserService if not provided."""
        api = AuthAPI()
        assert isinstance(api.user_service, UserService)

    def test_auth_api_uses_provided_user_service(self) -> None:
        """AuthAPI should use provided UserService."""
        user_service = UserService()
        api = AuthAPI(user_service=user_service)
        assert api.user_service is user_service


@pytest.mark.unit
class TestAuthAPILogin:
    """Test AuthAPI.login method."""

    @pytest.fixture
    def api(self) -> AuthAPI:
        """Create AuthAPI with mocked user service."""
        user_service = MagicMock(spec=UserService)
        return AuthAPI(user_service=user_service)

    @pytest.fixture
    def mock_db(self) -> AsyncMock:
        """Create mock database session."""
        return AsyncMock()

    @patch("pattern_stack.molecules.apis.auth.verify_password")
    @patch("pattern_stack.molecules.apis.auth.create_access_token")
    @patch("pattern_stack.molecules.apis.auth.create_refresh_token")
    async def test_login_success(
        self,
        mock_refresh_token: MagicMock,
        mock_access_token: MagicMock,
        mock_verify: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """login should return AuthResult on success."""
        # Setup
        user_id = uuid4()
        mock_user = MagicMock(spec=User)
        mock_user.id = user_id
        mock_user.email = "test@example.com"
        mock_user.first_name = "Test"
        mock_user.last_name = "User"
        mock_user.display_name = "Test User"
        mock_user.reference_number = "USR-2025-ABC123"
        mock_user.password_hash = "hashed_password"
        mock_user.is_active = True

        api.user_service.get_by_email = AsyncMock(return_value=mock_user)
        mock_verify.return_value = True
        mock_access_token.return_value = "access_token"
        mock_refresh_token.return_value = "refresh_token"

        credentials = LoginRequest(email="test@example.com", password="password123")

        # Execute
        result = await api.login(mock_db, credentials)

        # Verify
        assert result is not None
        assert isinstance(result, AuthResult)
        assert result.user_id == user_id
        assert result.access_token == "access_token"
        assert result.refresh_token == "refresh_token"

    async def test_login_user_not_found(self, api: AuthAPI, mock_db: AsyncMock) -> None:
        """login should return None when user not found."""
        api.user_service.get_by_email = AsyncMock(return_value=None)

        credentials = LoginRequest(email="notfound@example.com", password="password123")
        result = await api.login(mock_db, credentials)

        assert result is None

    async def test_login_no_password_hash(
        self, api: AuthAPI, mock_db: AsyncMock
    ) -> None:
        """login should return None when user has no password (OAuth-only)."""
        mock_user = MagicMock(spec=User)
        mock_user.password_hash = None

        api.user_service.get_by_email = AsyncMock(return_value=mock_user)

        credentials = LoginRequest(email="oauth@example.com", password="password123")
        result = await api.login(mock_db, credentials)

        assert result is None

    @patch("pattern_stack.molecules.apis.auth.verify_password")
    async def test_login_wrong_password(
        self,
        mock_verify: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """login should return None when password is wrong."""
        mock_user = MagicMock(spec=User)
        mock_user.password_hash = "hashed_password"

        api.user_service.get_by_email = AsyncMock(return_value=mock_user)
        mock_verify.return_value = False

        credentials = LoginRequest(email="test@example.com", password="wrong_password")
        result = await api.login(mock_db, credentials)

        assert result is None

    @patch("pattern_stack.molecules.apis.auth.verify_password")
    async def test_login_inactive_user(
        self,
        mock_verify: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """login should return None when user is inactive."""
        mock_user = MagicMock(spec=User)
        mock_user.password_hash = "hashed_password"
        mock_user.is_active = False

        api.user_service.get_by_email = AsyncMock(return_value=mock_user)
        mock_verify.return_value = True

        credentials = LoginRequest(email="inactive@example.com", password="password123")
        result = await api.login(mock_db, credentials)

        assert result is None


@pytest.mark.unit
class TestAuthAPIRegister:
    """Test AuthAPI.register method."""

    @pytest.fixture
    def api(self) -> AuthAPI:
        """Create AuthAPI with mocked user service."""
        user_service = MagicMock(spec=UserService)
        return AuthAPI(user_service=user_service)

    @pytest.fixture
    def mock_db(self) -> AsyncMock:
        """Create mock database session."""
        return AsyncMock()

    @patch("pattern_stack.molecules.apis.auth.validate_password_strength")
    @patch("pattern_stack.molecules.apis.auth.get_password_hash")
    @patch("pattern_stack.molecules.apis.auth.create_access_token")
    @patch("pattern_stack.molecules.apis.auth.create_refresh_token")
    async def test_register_success(
        self,
        mock_refresh_token: MagicMock,
        mock_access_token: MagicMock,
        mock_hash: MagicMock,
        mock_validate: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """register should create user and return AuthResult."""
        # Setup
        user_id = uuid4()
        mock_user = MagicMock(spec=User)
        mock_user.id = user_id
        mock_user.email = "new@example.com"
        mock_user.first_name = "New"
        mock_user.last_name = "User"
        mock_user.display_name = "New User"
        mock_user.reference_number = "USR-2025-XYZ789"

        mock_validate.return_value = (True, [])
        mock_hash.return_value = "hashed_password"
        mock_access_token.return_value = "access_token"
        mock_refresh_token.return_value = "refresh_token"

        api.user_service.get_by_email = AsyncMock(return_value=None)
        api.user_service.create = AsyncMock(return_value=mock_user)

        data = RegisterRequest(
            first_name="New",
            last_name="User",
            email="new@example.com",
            password="securepassword123",
        )

        # Execute
        result = await api.register(mock_db, data)

        # Verify
        assert isinstance(result, AuthResult)
        assert result.user_id == user_id

    @patch("pattern_stack.molecules.apis.auth.validate_password_strength")
    async def test_register_weak_password(
        self,
        mock_validate: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """register should raise WeakPasswordError for weak password."""
        mock_validate.return_value = (False, ["Too short"])

        data = RegisterRequest(
            first_name="New",
            last_name="User",
            email="new@example.com",
            password="weak1234",
        )

        with pytest.raises(WeakPasswordError, match="Password too weak"):
            await api.register(mock_db, data)

    @patch("pattern_stack.molecules.apis.auth.validate_password_strength")
    async def test_register_email_exists(
        self,
        mock_validate: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """register should raise EmailAlreadyRegisteredError if email exists."""
        mock_validate.return_value = (True, [])
        api.user_service.get_by_email = AsyncMock(return_value=MagicMock(spec=User))

        data = RegisterRequest(
            first_name="New",
            last_name="User",
            email="existing@example.com",
            password="securepassword123",
        )

        with pytest.raises(
            EmailAlreadyRegisteredError, match="Email already registered"
        ):
            await api.register(mock_db, data)


@pytest.mark.unit
class TestAuthAPIRefreshTokens:
    """Test AuthAPI.refresh_tokens method."""

    @pytest.fixture
    def api(self) -> AuthAPI:
        """Create AuthAPI with mocked user service."""
        user_service = MagicMock(spec=UserService)
        return AuthAPI(user_service=user_service)

    @pytest.fixture
    def mock_db(self) -> AsyncMock:
        """Create mock database session."""
        return AsyncMock()

    @patch("pattern_stack.molecules.apis.auth.decode_token")
    @patch("pattern_stack.molecules.apis.auth.create_access_token")
    async def test_refresh_tokens_success(
        self,
        mock_create: MagicMock,
        mock_decode: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """refresh_tokens should return new access token."""
        user_id = uuid4()
        mock_user = MagicMock(spec=User)
        mock_user.is_active = True

        mock_decode.return_value = {"sub": str(user_id), "type": "refresh"}
        mock_create.return_value = "new_access_token"
        api.user_service.get = AsyncMock(return_value=mock_user)

        result = await api.refresh_tokens(mock_db, "valid.refresh.token")

        assert isinstance(result, RefreshResult)
        assert result.access_token == "new_access_token"
        api.user_service.get.assert_called_once_with(mock_db, user_id)

    @patch("pattern_stack.molecules.apis.auth.decode_token")
    async def test_refresh_tokens_invalid_token(
        self,
        mock_decode: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """refresh_tokens should raise for invalid token."""
        mock_decode.return_value = None

        with pytest.raises(InvalidRefreshTokenError, match="Invalid or expired"):
            await api.refresh_tokens(mock_db, "invalid.token")

    @patch("pattern_stack.molecules.apis.auth.decode_token")
    async def test_refresh_tokens_wrong_type(
        self,
        mock_decode: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """refresh_tokens should raise for access token (wrong type)."""
        mock_decode.return_value = {"sub": "user-123", "type": "access"}

        with pytest.raises(InvalidRefreshTokenError, match="Not a refresh token"):
            await api.refresh_tokens(mock_db, "access.token.used.as.refresh")

    @patch("pattern_stack.molecules.apis.auth.decode_token")
    async def test_refresh_tokens_no_subject(
        self,
        mock_decode: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """refresh_tokens should raise when token has no subject."""
        mock_decode.return_value = {"type": "refresh"}

        with pytest.raises(InvalidRefreshTokenError, match="Invalid token payload"):
            await api.refresh_tokens(mock_db, "token.without.sub")

    @patch("pattern_stack.molecules.apis.auth.decode_token")
    async def test_refresh_tokens_user_not_found(
        self,
        mock_decode: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """refresh_tokens should raise when user not found."""
        user_id = uuid4()
        mock_decode.return_value = {"sub": str(user_id), "type": "refresh"}
        api.user_service.get = AsyncMock(return_value=None)

        with pytest.raises(InvalidRefreshTokenError, match="User not found"):
            await api.refresh_tokens(mock_db, "valid.token")

    @patch("pattern_stack.molecules.apis.auth.decode_token")
    async def test_refresh_tokens_inactive_user(
        self,
        mock_decode: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """refresh_tokens should raise when user is inactive."""
        user_id = uuid4()
        mock_user = MagicMock(spec=User)
        mock_user.is_active = False

        mock_decode.return_value = {"sub": str(user_id), "type": "refresh"}
        api.user_service.get = AsyncMock(return_value=mock_user)

        with pytest.raises(InvalidRefreshTokenError, match="User is not active"):
            await api.refresh_tokens(mock_db, "valid.token")


@pytest.mark.unit
class TestAuthAPIGetCurrentUser:
    """Test AuthAPI.get_current_user method."""

    @pytest.fixture
    def api(self) -> AuthAPI:
        """Create AuthAPI with mocked user service."""
        user_service = MagicMock(spec=UserService)
        return AuthAPI(user_service=user_service)

    @pytest.fixture
    def mock_db(self) -> AsyncMock:
        """Create mock database session."""
        return AsyncMock()

    @patch("pattern_stack.molecules.apis.auth.decode_token")
    async def test_get_current_user_success(
        self,
        mock_decode: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """get_current_user should return user for valid token."""
        user_id = uuid4()
        mock_user = MagicMock(spec=User)
        mock_user.is_active = True

        mock_decode.return_value = {"sub": str(user_id), "type": "access"}
        api.user_service.get = AsyncMock(return_value=mock_user)

        result = await api.get_current_user(mock_db, "valid.access.token")

        assert result is mock_user

    @patch("pattern_stack.molecules.apis.auth.decode_token")
    async def test_get_current_user_invalid_token(
        self,
        mock_decode: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """get_current_user should return None for invalid token."""
        mock_decode.return_value = None

        result = await api.get_current_user(mock_db, "invalid.token")

        assert result is None

    @patch("pattern_stack.molecules.apis.auth.decode_token")
    async def test_get_current_user_wrong_token_type(
        self,
        mock_decode: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """get_current_user should return None for refresh token."""
        mock_decode.return_value = {"sub": str(uuid4()), "type": "refresh"}

        result = await api.get_current_user(mock_db, "refresh.token")

        assert result is None

    @patch("pattern_stack.molecules.apis.auth.decode_token")
    async def test_get_current_user_inactive_user(
        self,
        mock_decode: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """get_current_user should return None for inactive user."""
        user_id = uuid4()
        mock_user = MagicMock(spec=User)
        mock_user.is_active = False

        mock_decode.return_value = {"sub": str(user_id), "type": "access"}
        api.user_service.get = AsyncMock(return_value=mock_user)

        result = await api.get_current_user(mock_db, "valid.token")

        assert result is None

    @patch("pattern_stack.molecules.apis.auth.decode_token")
    async def test_get_current_user_not_found(
        self,
        mock_decode: MagicMock,
        api: AuthAPI,
        mock_db: AsyncMock,
    ) -> None:
        """get_current_user should return None when user not found."""
        user_id = uuid4()

        mock_decode.return_value = {"sub": str(user_id), "type": "access"}
        api.user_service.get = AsyncMock(return_value=None)

        result = await api.get_current_user(mock_db, "valid.token")

        assert result is None
