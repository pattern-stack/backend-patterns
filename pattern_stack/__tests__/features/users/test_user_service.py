"""Tests for the UserService."""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from pattern_stack.features.users import User, UserService


@pytest.mark.unit
class TestUserServiceConfiguration:
    """Test UserService configuration."""

    def test_service_model_is_user(self) -> None:
        """UserService.model should be User."""
        assert UserService.model is User

    def test_service_inherits_from_base_service(self) -> None:
        """UserService should inherit from BaseService."""
        from pattern_stack.atoms.patterns.services import BaseService

        assert issubclass(UserService, BaseService)


@pytest.mark.unit
class TestUserServiceGetByEmail:
    """Test UserService.get_by_email method."""

    @pytest.fixture
    def service(self) -> UserService:
        """Create a UserService instance."""
        return UserService()

    @pytest.fixture
    def mock_db(self) -> AsyncMock:
        """Create a mock database session."""
        return AsyncMock()

    async def test_get_by_email_returns_user_when_found(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """get_by_email should return user when email matches."""
        # Create a mock user
        mock_user = MagicMock(spec=User)
        mock_user.email = "found@example.com"

        # Mock get_by_field to return the mock user
        service.get_by_field = AsyncMock(return_value=mock_user)

        result = await service.get_by_email(mock_db, "found@example.com")

        service.get_by_field.assert_called_once_with(
            mock_db, "email", "found@example.com"
        )
        assert result is mock_user

    async def test_get_by_email_returns_none_when_not_found(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """get_by_email should return None when email not found."""
        service.get_by_field = AsyncMock(return_value=None)

        result = await service.get_by_email(mock_db, "notfound@example.com")

        service.get_by_field.assert_called_once_with(
            mock_db, "email", "notfound@example.com"
        )
        assert result is None


@pytest.mark.unit
class TestUserServiceDeactivate:
    """Test UserService.deactivate method."""

    @pytest.fixture
    def service(self) -> UserService:
        """Create a UserService instance."""
        return UserService()

    @pytest.fixture
    def mock_db(self) -> AsyncMock:
        """Create a mock database session."""
        return AsyncMock()

    async def test_deactivate_sets_is_active_false(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """deactivate should set is_active to False."""
        user_id = uuid4()
        mock_user = MagicMock(spec=User)
        mock_user.is_active = True

        service.get = AsyncMock(return_value=mock_user)

        result = await service.deactivate(mock_db, user_id)

        service.get.assert_called_once_with(mock_db, user_id)
        assert mock_user.is_active is False
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once_with(mock_user)
        assert result is mock_user

    async def test_deactivate_raises_for_not_found(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """deactivate should raise ValueError when user not found."""
        user_id = uuid4()
        service.get = AsyncMock(return_value=None)

        with pytest.raises(ValueError, match="User not found"):
            await service.deactivate(mock_db, user_id)


@pytest.mark.unit
class TestUserServiceReactivate:
    """Test UserService.reactivate method."""

    @pytest.fixture
    def service(self) -> UserService:
        """Create a UserService instance."""
        return UserService()

    @pytest.fixture
    def mock_db(self) -> AsyncMock:
        """Create a mock database session."""
        return AsyncMock()

    async def test_reactivate_sets_is_active_true(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """reactivate should set is_active to True."""
        user_id = uuid4()
        mock_user = MagicMock(spec=User)
        mock_user.is_active = False

        service.get = AsyncMock(return_value=mock_user)

        result = await service.reactivate(mock_db, user_id)

        service.get.assert_called_once_with(mock_db, user_id)
        assert mock_user.is_active is True
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once_with(mock_user)
        assert result is mock_user

    async def test_reactivate_raises_for_not_found(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """reactivate should raise ValueError when user not found."""
        user_id = uuid4()
        service.get = AsyncMock(return_value=None)

        with pytest.raises(ValueError, match="User not found"):
            await service.reactivate(mock_db, user_id)


@pytest.mark.unit
class TestUserServiceGetByOAuth:
    """Test UserService.get_by_oauth method."""

    @pytest.fixture
    def service(self) -> UserService:
        """Create a UserService instance."""
        return UserService()

    @pytest.fixture
    def mock_db(self) -> AsyncMock:
        """Create a mock database session."""
        return AsyncMock()

    async def test_get_by_oauth_returns_user_when_found(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """get_by_oauth should return user when OAuth account matches."""
        mock_user = MagicMock(spec=User)
        mock_user.oauth_accounts = {"google": {"id": "google-123"}}

        service.list = AsyncMock(return_value=([mock_user], 1))

        result = await service.get_by_oauth(mock_db, "google", "google-123")

        assert result is mock_user

    async def test_get_by_oauth_returns_none_when_provider_not_found(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """get_by_oauth should return None when provider not in accounts."""
        mock_user = MagicMock(spec=User)
        mock_user.oauth_accounts = {"github": {"id": "github-456"}}

        service.list = AsyncMock(return_value=([mock_user], 1))

        result = await service.get_by_oauth(mock_db, "google", "google-123")

        assert result is None

    async def test_get_by_oauth_returns_none_when_id_not_match(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """get_by_oauth should return None when provider ID doesn't match."""
        mock_user = MagicMock(spec=User)
        mock_user.oauth_accounts = {"google": {"id": "different-id"}}

        service.list = AsyncMock(return_value=([mock_user], 1))

        result = await service.get_by_oauth(mock_db, "google", "google-123")

        assert result is None

    async def test_get_by_oauth_returns_none_when_no_users(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """get_by_oauth should return None when no users exist."""
        service.list = AsyncMock(return_value=([], 0))

        result = await service.get_by_oauth(mock_db, "google", "google-123")

        assert result is None

    async def test_get_by_oauth_handles_empty_oauth_accounts(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """get_by_oauth should handle users with empty oauth_accounts."""
        mock_user = MagicMock(spec=User)
        mock_user.oauth_accounts = {}

        service.list = AsyncMock(return_value=([mock_user], 1))

        result = await service.get_by_oauth(mock_db, "google", "google-123")

        assert result is None

    async def test_get_by_oauth_handles_none_oauth_accounts(
        self, service: UserService, mock_db: AsyncMock
    ) -> None:
        """get_by_oauth should handle users with None oauth_accounts."""
        mock_user = MagicMock(spec=User)
        mock_user.oauth_accounts = None

        service.list = AsyncMock(return_value=([mock_user], 1))

        result = await service.get_by_oauth(mock_db, "google", "google-123")

        assert result is None
