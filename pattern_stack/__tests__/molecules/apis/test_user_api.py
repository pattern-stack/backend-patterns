"""Tests for UserAPI facade with permission checking and response shaping.

This test suite follows strict TDD principles and covers:
- Permission-based access control
- CRUD operations with validation
- Composite business operations
- Response shaping and field filtering
"""

import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.api.exceptions import ForbiddenException, NotFoundException
from pattern_stack.atoms.api.pagination import PaginationParams
from pattern_stack.features.users.models import User
from pattern_stack.features.users.schemas import UserCreate, UserUpdate
from pattern_stack.molecules.apis.user import UserAPI
from pattern_stack.molecules.entities.user import UserEntity

# ============================================================
# Test Fixtures
# ============================================================


@pytest.fixture
def user_api():
    """Create UserAPI instance with mocked dependencies."""
    mock_entity = AsyncMock(spec=UserEntity)
    return UserAPI(user_entity=mock_entity)


@pytest.fixture
def mock_session():
    """Mock database session."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def sample_user():
    """Create a sample user for testing."""
    return User(
        id=uuid.uuid4(),
        email="user@example.com",
        username="testuser",
        first_name="John",
        last_name="Doe",
        display_name="John Doe",
        hashed_password="hashed_password",
        is_active=True,
        is_superuser=False,
        email_verified_at=datetime.now(UTC),
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
        timezone="UTC",
        locale="en-US",
    )


@pytest.fixture
def admin_user():
    """Create an admin user for testing."""
    return User(
        id=uuid.uuid4(),
        email="admin@example.com",
        username="admin",
        first_name="Admin",
        last_name="User",
        display_name="Admin User",
        hashed_password="hashed_password",
        is_active=True,
        is_superuser=True,
        email_verified_at=datetime.now(UTC),
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
        timezone="UTC",
        locale="en-US",
    )


@pytest.fixture
def other_user():
    """Create another user for permission testing."""
    return User(
        id=uuid.uuid4(),
        email="other@example.com",
        username="otheruser",
        first_name="Jane",
        last_name="Smith",
        display_name="Jane Smith",
        hashed_password="hashed_password",
        is_active=True,
        is_superuser=False,
        email_verified_at=datetime.now(UTC),
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
        timezone="UTC",
        locale="en-US",
    )


# ============================================================
# Permission Tests
# ============================================================


class TestPermissions:
    """Test permission checking in UserAPI."""

    async def test_get_user_owner_sees_all_fields(
        self, user_api, mock_session, sample_user
    ):
        """Owner should see all fields including sensitive data."""
        # Mock entity to return enriched user data
        enriched_data = {
            "user": sample_user,
            "permissions": ["users.read", "users.write"],
            "active_sessions": [],
            "metadata": {"profile_completeness": 80},
        }
        user_api.user_entity.get_user_enriched.return_value = enriched_data

        result = await user_api.get_user(mock_session, sample_user.id, sample_user)

        # Owner should see all fields including email and sensitive data
        assert result["data"]["email"] == sample_user.email
        assert result["data"]["username"] == sample_user.username
        assert result["data"]["is_active"] == sample_user.is_active
        assert "permissions" in result["data"]
        assert "metadata" in result["data"]

        user_api.user_entity.get_user_enriched.assert_called_once_with(
            mock_session, sample_user.id
        )

    async def test_get_user_other_sees_public_fields(
        self, user_api, mock_session, sample_user, other_user
    ):
        """Other users should only see public fields."""
        # Mock entity to return enriched user data
        enriched_data = {
            "user": sample_user,
            "permissions": ["users.read", "users.write"],
            "active_sessions": [],
            "metadata": {"profile_completeness": 80},
        }
        user_api.user_entity.get_user_enriched.return_value = enriched_data

        result = await user_api.get_user(mock_session, sample_user.id, other_user)

        # Other users should only see public fields
        assert "email" not in result["data"] or result["data"]["email"] is None
        assert result["data"]["username"] == sample_user.username
        assert result["data"]["display_name"] == sample_user.display_name
        assert "hashed_password" not in result["data"]
        assert "permissions" not in result["data"]
        assert "is_active" not in result["data"]

    async def test_get_user_admin_sees_all_fields(
        self, user_api, mock_session, sample_user, admin_user
    ):
        """Admin should see all fields including administrative data."""
        # Mock entity to return enriched user data
        enriched_data = {
            "user": sample_user,
            "permissions": ["users.read", "users.write"],
            "active_sessions": [],
            "metadata": {"profile_completeness": 80},
        }
        user_api.user_entity.get_user_enriched.return_value = enriched_data

        result = await user_api.get_user(mock_session, sample_user.id, admin_user)

        # Admin should see all fields
        assert result["data"]["email"] == sample_user.email
        assert result["data"]["username"] == sample_user.username
        assert result["data"]["is_active"] == sample_user.is_active
        assert result["data"]["is_superuser"] == sample_user.is_superuser
        assert "permissions" in result["data"]
        assert "metadata" in result["data"]

    async def test_update_user_owner_allowed(self, user_api, mock_session, sample_user):
        """User should be able to update their own profile."""
        updates = UserUpdate(first_name="Updated", timezone="America/New_York")

        # Create updated user manually
        updated_user = User(
            id=sample_user.id,
            email=sample_user.email,
            username=sample_user.username,
            first_name="Updated",  # The updated field
            last_name=sample_user.last_name,
            display_name=sample_user.display_name,
            hashed_password=sample_user.hashed_password,
            is_active=sample_user.is_active,
            is_superuser=sample_user.is_superuser,
            email_verified_at=sample_user.email_verified_at,
            created_at=sample_user.created_at,
            updated_at=sample_user.updated_at,
            timezone="America/New_York",  # The updated field
            locale=sample_user.locale,
        )

        user_api.user_entity.update_user.return_value = updated_user

        result = await user_api.update_user(
            mock_session, sample_user.id, updates, sample_user
        )

        assert result["data"]["first_name"] == "Updated"
        user_api.user_entity.update_user.assert_called_once_with(
            mock_session, sample_user.id, updates
        )

    async def test_update_user_other_denied(
        self, user_api, mock_session, sample_user, other_user
    ):
        """Other users should not be able to update a user's profile."""
        updates = UserUpdate(first_name="Hacked")

        with pytest.raises(ForbiddenException):
            await user_api.update_user(
                mock_session, sample_user.id, updates, other_user
            )

        user_api.user_entity.update_user.assert_not_called()

    async def test_update_user_admin_allowed(
        self, user_api, mock_session, sample_user, admin_user
    ):
        """Admin should be able to update any user's profile."""
        updates = UserUpdate(is_active=False)

        # Create updated user manually
        updated_user = User(
            id=sample_user.id,
            email=sample_user.email,
            username=sample_user.username,
            first_name=sample_user.first_name,
            last_name=sample_user.last_name,
            display_name=sample_user.display_name,
            hashed_password=sample_user.hashed_password,
            is_active=False,  # The updated field
            is_superuser=sample_user.is_superuser,
            email_verified_at=sample_user.email_verified_at,
            created_at=sample_user.created_at,
            updated_at=sample_user.updated_at,
            timezone=sample_user.timezone,
            locale=sample_user.locale,
        )

        user_api.user_entity.update_user.return_value = updated_user

        result = await user_api.update_user(
            mock_session, sample_user.id, updates, admin_user
        )

        assert result["data"]["is_active"] is False
        user_api.user_entity.update_user.assert_called_once_with(
            mock_session, sample_user.id, updates
        )

    async def test_delete_user_admin_only(
        self, user_api, mock_session, sample_user, other_user, admin_user
    ):
        """Only admin should be able to delete users."""
        user_api.user_entity.delete_user.return_value = True

        # Regular user cannot delete
        with pytest.raises(ForbiddenException):
            await user_api.delete_user(mock_session, sample_user.id, other_user)

        # Owner cannot delete themselves
        with pytest.raises(ForbiddenException):
            await user_api.delete_user(mock_session, sample_user.id, sample_user)

        # Admin can delete
        result = await user_api.delete_user(mock_session, sample_user.id, admin_user)

        assert result["data"]["success"] is True
        user_api.user_entity.delete_user.assert_called_once_with(
            mock_session, sample_user.id, cascade=True
        )

    async def test_suspend_user_admin_only(
        self, user_api, mock_session, sample_user, other_user, admin_user
    ):
        """Only admin should be able to suspend users."""
        # Create suspended user manually
        suspended_user = User(
            id=sample_user.id,
            email=sample_user.email,
            username=sample_user.username,
            first_name=sample_user.first_name,
            last_name=sample_user.last_name,
            display_name=sample_user.display_name,
            hashed_password=sample_user.hashed_password,
            is_active=False,  # The suspended field
            is_superuser=sample_user.is_superuser,
            email_verified_at=sample_user.email_verified_at,
            created_at=sample_user.created_at,
            updated_at=sample_user.updated_at,
            timezone=sample_user.timezone,
            locale=sample_user.locale,
        )
        user_api.user_entity.update_user.return_value = suspended_user

        # Regular user cannot suspend
        with pytest.raises(ForbiddenException):
            await user_api.suspend_user(mock_session, sample_user.id, other_user)

        # Admin can suspend
        result = await user_api.suspend_user(mock_session, sample_user.id, admin_user)

        assert result["data"]["is_active"] is False
        user_api.user_entity.update_user.assert_called_once()

    async def test_get_user_not_found(self, user_api, mock_session, sample_user):
        """Get user should raise NotFoundException when user doesn't exist."""
        # Mock entity to return None (user not found)
        user_api.user_entity.get_user_enriched.return_value = None

        with pytest.raises(NotFoundException, match="User not found"):
            await user_api.get_user(mock_session, uuid.uuid4(), sample_user)

        user_api.user_entity.get_user_enriched.assert_called_once()

    async def test_get_user_permission_denied_no_auth(
        self, user_api, mock_session, sample_user
    ):
        """Get user should raise ForbiddenException when viewer is None."""
        # Mock entity to return enriched user data
        enriched_data = {
            "user": sample_user,
            "permissions": ["users.read"],
            "active_sessions": [],
            "metadata": {"profile_completeness": 80},
        }
        user_api.user_entity.get_user_enriched.return_value = enriched_data

        # None user should be denied access
        with pytest.raises(ForbiddenException, match="Access denied"):
            await user_api.get_user(mock_session, sample_user.id, None)

        user_api.user_entity.get_user_enriched.assert_called_once()


# ============================================================
# CRUD Tests
# ============================================================


class TestCRUDOperations:
    """Test CRUD operations with validation."""

    async def test_create_user_validates_data(self, user_api, mock_session):
        """User creation should validate input data."""
        user_data = UserCreate(
            email="test@example.com",
            password="SecurePass123!",
            first_name="Test",
            last_name="User",
        )
        created_user = User(
            id=uuid.uuid4(),
            email="test@example.com",
            first_name="Test",
            last_name="User",
            hashed_password="hashed_password",
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        user_api.user_entity.create_user.return_value = created_user

        result = await user_api.create_user(mock_session, user_data)

        assert result["data"]["email"] == "test@example.com"
        assert result["data"]["first_name"] == "Test"
        assert "hashed_password" not in result["data"]
        user_api.user_entity.create_user.assert_called_once_with(
            mock_session, user_data
        )

    async def test_create_user_hashes_password(self, user_api, mock_session):
        """Password should be hashed during creation."""
        user_data = UserCreate(
            email="test@example.com",
            password="PlainPassword123!",
            first_name="Test",
            last_name="User",
        )
        created_user = User(
            id=uuid.uuid4(),
            email="test@example.com",
            first_name="Test",
            last_name="User",
            hashed_password="$2b$12$hashedpassword",
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        user_api.user_entity.create_user.return_value = created_user

        result = await user_api.create_user(mock_session, user_data)

        # Verify password is not in response
        assert "password" not in result["data"]
        assert "hashed_password" not in result["data"]

        # Verify entity was called to handle password hashing
        user_api.user_entity.create_user.assert_called_once_with(
            mock_session, user_data
        )

    async def test_list_users_with_pagination(self, user_api, mock_session, admin_user):
        """List users should support pagination."""
        # Mock the user_service.list_users method
        mock_users = [
            User(
                id=uuid.uuid4(),
                email=f"user{i}@example.com",
                first_name=f"User{i}",
                last_name="Test",
                hashed_password="$2b$12$hashed",
            )
            for i in range(3)
        ]

        user_api.user_entity.user_service = AsyncMock()
        user_api.user_entity.user_service.list_users.return_value = (mock_users, 25)

        pagination = PaginationParams(page=2, size=10)

        result = await user_api.list_users(mock_session, pagination, admin_user)

        # Verify service was called with correct pagination
        user_api.user_entity.user_service.list_users.assert_called_once_with(
            mock_session, offset=10, limit=10
        )

        # Verify response structure
        assert len(result["data"]) == 3
        assert result["pagination"]["page"] == 2
        assert result["pagination"]["size"] == 10
        assert result["pagination"]["total"] == 25

        # Verify users are properly shaped
        for user_data in result["data"]:
            assert "id" in user_data
            assert "email" in user_data
            assert "first_name" in user_data

    async def test_list_users_filters_by_permission(
        self, user_api, mock_session, other_user
    ):
        """List users should filter results based on viewer permissions."""
        # Mock users with different permission levels
        mock_users = [
            User(
                id=uuid.uuid4(),
                email="public@example.com",
                first_name="Public",
                last_name="User",
                hashed_password="$2b$12$hashed",
            ),
            User(
                id=other_user.id,  # The viewer themselves
                email=other_user.email,
                first_name=other_user.first_name,
                last_name=other_user.last_name,
                hashed_password="$2b$12$hashed",
            ),
        ]

        user_api.user_entity.user_service = AsyncMock()
        user_api.user_entity.user_service.list_users.return_value = (mock_users, 2)

        pagination = PaginationParams(page=1, size=10)

        result = await user_api.list_users(mock_session, pagination, other_user)

        # Verify service was called
        user_api.user_entity.user_service.list_users.assert_called_once_with(
            mock_session, offset=0, limit=10
        )

        # Verify response structure
        assert len(result["data"]) == 2
        assert result["pagination"]["total"] == 2

        # Non-admin users should see limited fields of others but full fields of themselves
        for user_data in result["data"]:
            assert "id" in user_data
            # For non-admin users, they can only see public fields (id, username, display_name) of others
            # and full fields of themselves. Since we have mixed users in the result,
            # we can't assume email is visible in all cases
            if user_data["id"] == other_user.id:
                # User can see their own email
                assert "email" in user_data
            else:
                # User can only see public fields of others
                assert set(user_data.keys()).issubset(
                    {"id", "username", "display_name"}
                )

    async def test_update_user_partial_update(
        self, user_api, mock_session, sample_user
    ):
        """Partial user updates should work correctly."""
        updates = UserUpdate(timezone="America/Los_Angeles")

        # Create updated user manually
        updated_user = User(
            id=sample_user.id,
            email=sample_user.email,
            username=sample_user.username,
            first_name=sample_user.first_name,
            last_name=sample_user.last_name,
            display_name=sample_user.display_name,
            hashed_password=sample_user.hashed_password,
            is_active=sample_user.is_active,
            is_superuser=sample_user.is_superuser,
            email_verified_at=sample_user.email_verified_at,
            created_at=sample_user.created_at,
            updated_at=sample_user.updated_at,
            timezone="America/Los_Angeles",  # The updated field
            locale=sample_user.locale,
        )

        user_api.user_entity.update_user.return_value = updated_user

        result = await user_api.update_user(
            mock_session, sample_user.id, updates, sample_user
        )

        assert result["data"]["timezone"] == "America/Los_Angeles"
        assert result["data"]["email"] == sample_user.email  # Other fields unchanged
        user_api.user_entity.update_user.assert_called_once_with(
            mock_session, sample_user.id, updates
        )

    async def test_update_user_not_found(self, user_api, mock_session, sample_user):
        """Updating non-existent user should raise NotFoundException."""
        updates = UserUpdate(first_name="Updated")
        user_api.user_entity.update_user.side_effect = ValueError("User not found")

        with pytest.raises(NotFoundException):
            await user_api.update_user(
                mock_session, sample_user.id, updates, sample_user
            )

    async def test_update_user_general_value_error(
        self, user_api, mock_session, sample_user
    ):
        """Update user should re-raise ValueError that doesn't contain 'not found'."""
        updates = UserUpdate(first_name="Updated")
        user_api.user_entity.update_user.side_effect = ValueError("Invalid data format")

        with pytest.raises(ValueError, match="Invalid data format"):
            await user_api.update_user(
                mock_session, sample_user.id, updates, sample_user
            )

    async def test_delete_user_cascades(
        self, user_api, mock_session, sample_user, admin_user
    ):
        """Delete should cascade to remove related data."""
        user_api.user_entity.delete_user.return_value = True

        result = await user_api.delete_user(mock_session, sample_user.id, admin_user)

        assert result["data"]["success"] is True
        user_api.user_entity.delete_user.assert_called_once_with(
            mock_session, sample_user.id, cascade=True
        )

    async def test_delete_user_not_found(self, user_api, mock_session, admin_user):
        """Deleting non-existent user should raise NotFoundException."""
        user_id = uuid.uuid4()
        user_api.user_entity.delete_user.return_value = False

        with pytest.raises(NotFoundException):
            await user_api.delete_user(mock_session, user_id, admin_user)

    async def test_create_user_rate_limiting(self, user_api, mock_session):
        """User creation should be rate limited per IP."""
        from unittest.mock import patch

        from pattern_stack.atoms.api.exceptions import TooManyRequestsException

        user_data = UserCreate(
            email="test@example.com",
            password="SecurePass123!",
            first_name="Test",
            last_name="User",
        )

        # Mock rate_limit_check to return False (rate limit exceeded)
        with patch(
            "pattern_stack.molecules.apis.user.rate_limit_check",
            return_value=(False, 0),
        ):
            with pytest.raises(TooManyRequestsException) as exc_info:
                await user_api.create_user(
                    mock_session, user_data, client_ip="192.168.1.1"
                )

            assert "Too many account creation attempts" in str(exc_info.value.message)

        # Verify that the entity method was not called when rate limited
        user_api.user_entity.create_user.assert_not_called()

    async def test_create_user_rate_limiting_allowed(self, user_api, mock_session):
        """User creation should work when rate limit is not exceeded."""
        from unittest.mock import patch

        user_data = UserCreate(
            email="test@example.com",
            password="SecurePass123!",
            first_name="Test",
            last_name="User",
        )

        created_user = User(
            id=uuid.uuid4(),
            email="test@example.com",
            username="test@example.com",
            first_name="Test",
            last_name="User",
            display_name="Test User",
            hashed_password="hashed",
            is_active=True,
            is_superuser=False,
            email_verified_at=datetime.now(UTC),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
            timezone="UTC",
            locale="en-US",
        )

        user_api.user_entity.create_user.return_value = created_user

        # Mock rate_limit_check to return True (rate limit not exceeded)
        with patch(
            "pattern_stack.molecules.apis.user.rate_limit_check", return_value=(True, 4)
        ):
            result = await user_api.create_user(
                mock_session, user_data, client_ip="192.168.1.1"
            )

        # Verify that rate limiting was checked with correct parameters
        # This is a bit tricky to test directly, but we verify the entity method was called
        user_api.user_entity.create_user.assert_called_once_with(
            mock_session, user_data
        )
        assert result["data"]["email"] == "test@example.com"

    async def test_create_user_no_client_ip(self, user_api, mock_session):
        """User creation should work without client_ip (no rate limiting)."""
        user_data = UserCreate(
            email="test@example.com",
            password="SecurePass123!",
            first_name="Test",
            last_name="User",
        )

        created_user = User(
            id=uuid.uuid4(),
            email="test@example.com",
            username="test@example.com",
            first_name="Test",
            last_name="User",
            display_name="Test User",
            hashed_password="hashed",
            is_active=True,
            is_superuser=False,
            email_verified_at=datetime.now(UTC),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
            timezone="UTC",
            locale="en-US",
        )

        user_api.user_entity.create_user.return_value = created_user

        result = await user_api.create_user(mock_session, user_data)

        # Should work without rate limiting when no client_ip is provided
        user_api.user_entity.create_user.assert_called_once_with(
            mock_session, user_data
        )
        assert result["data"]["email"] == "test@example.com"

    async def test_create_user_entity_value_error(self, user_api, mock_session):
        """Create user should re-raise ValueError from entity."""
        user_data = UserCreate(
            email="test@example.com",
            password="SecurePass123!",
            first_name="Test",
            last_name="User",
        )

        # Mock entity to raise ValueError (should be re-raised as-is)
        user_api.user_entity.create_user.side_effect = ValueError(
            "Email already exists"
        )

        with pytest.raises(ValueError, match="Email already exists"):
            await user_api.create_user(mock_session, user_data)

        user_api.user_entity.create_user.assert_called_once_with(
            mock_session, user_data
        )

    async def test_create_user_entity_general_exception(self, user_api, mock_session):
        """Create user should wrap general exceptions in ValueError."""
        user_data = UserCreate(
            email="test@example.com",
            password="SecurePass123!",
            first_name="Test",
            last_name="User",
        )

        # Mock entity to raise generic Exception (should be wrapped in ValueError)
        user_api.user_entity.create_user.side_effect = Exception(
            "Database connection failed"
        )

        with pytest.raises(
            ValueError, match="User creation failed: Database connection failed"
        ):
            await user_api.create_user(mock_session, user_data)

        user_api.user_entity.create_user.assert_called_once_with(
            mock_session, user_data
        )


# ============================================================
# Composite Operations Tests
# ============================================================


class TestCompositeOperations:
    """Test composite business operations."""

    async def test_get_user_dashboard(self, user_api, mock_session, sample_user):
        """Dashboard should aggregate user data for owner."""
        enriched_data = {
            "user": sample_user,
            "permissions": ["users.read", "users.write"],
            "active_sessions": [{"id": "session1", "created_at": datetime.now(UTC)}],
            "metadata": {
                "profile_completeness": 85,
                "account_age_days": 30,
                "is_premium": False,
            },
        }
        user_api.user_entity.get_user_enriched.return_value = enriched_data

        result = await user_api.get_user_dashboard(
            mock_session, sample_user.id, sample_user
        )

        assert result["data"]["user"]["email"] == sample_user.email
        assert result["data"]["permissions"] == ["users.read", "users.write"]
        assert result["data"]["active_sessions_count"] == 1
        assert result["data"]["profile_completeness"] == 85
        assert result["data"]["account_age_days"] == 30

    async def test_get_user_dashboard_other_denied(
        self, user_api, mock_session, sample_user, other_user
    ):
        """Dashboard should not be accessible by other users."""
        with pytest.raises(ForbiddenException):
            await user_api.get_user_dashboard(mock_session, sample_user.id, other_user)

    async def test_get_user_profile(self, user_api, mock_session, sample_user):
        """Profile should compile user information."""
        enriched_data = {
            "user": sample_user,
            "permissions": ["users.read", "users.write"],
            "active_sessions": [],
            "metadata": {
                "profile_completeness": 75,
                "account_age_days": 15,
                "is_premium": False,
            },
        }
        user_api.user_entity.get_user_enriched.return_value = enriched_data

        # Mock the get_full_name method
        user_api.user_entity.get_full_name.return_value = "John Doe"

        result = await user_api.get_user_profile(
            mock_session, sample_user.id, sample_user
        )

        assert result["data"]["full_name"] == "John Doe"
        assert result["data"]["profile_completeness"] == 75
        assert result["data"]["email"] == sample_user.email

    async def test_get_user_profile_public_view(
        self, user_api, mock_session, sample_user, other_user
    ):
        """Profile should show limited info to other users."""
        enriched_data = {
            "user": sample_user,
            "permissions": ["users.read", "users.write"],
            "active_sessions": [],
            "metadata": {
                "profile_completeness": 75,
                "account_age_days": 15,
                "is_premium": False,
            },
        }
        user_api.user_entity.get_user_enriched.return_value = enriched_data
        user_api.user_entity.get_full_name.return_value = "John Doe"

        result = await user_api.get_user_profile(
            mock_session, sample_user.id, other_user
        )

        assert result["data"]["full_name"] == "John Doe"
        assert result["data"]["username"] == sample_user.username
        assert result["data"]["display_name"] == sample_user.display_name
        assert "email" not in result["data"] or result["data"]["email"] is None
        assert "profile_completeness" not in result["data"]

    async def test_get_user_settings(self, user_api, mock_session, sample_user):
        """Settings should be accessible to owner only."""
        enriched_data = {
            "user": sample_user,
            "permissions": ["users.read", "users.write"],
            "active_sessions": [],
            "metadata": {"profile_completeness": 80},
        }
        user_api.user_entity.get_user_enriched.return_value = enriched_data

        result = await user_api.get_user_settings(
            mock_session, sample_user.id, sample_user
        )

        # Verify user-specific overrides are applied
        assert result["data"]["timezone"] == sample_user.timezone
        assert result["data"]["locale"] == sample_user.locale

        # Verify configuration defaults are included
        assert result["data"]["email_notifications"] is True  # Default from config
        assert result["data"]["marketing_emails"] is False  # Default from config
        assert result["data"]["security_alerts"] is True  # Default from config
        assert result["data"]["theme"] == "system"  # Default from config
        assert result["data"]["language"] == "en"  # Default from config
        assert result["data"]["profile_public"] is True  # Default from config

        # Verify all expected setting categories are present
        expected_keys = {
            "email_notifications",
            "marketing_emails",
            "security_alerts",
            "push_notifications",
            "notification_frequency",
            "theme",
            "language",
            "timezone",
            "locale",
            "date_format",
            "time_format",
            "number_format",
            "profile_public",
            "show_email",
            "show_real_name",
            "track_activity",
            "share_analytics",
            "keep_data_on_delete",
            "high_contrast",
            "large_text",
            "reduce_motion",
            "screen_reader_mode",
            "keyboard_navigation",
        }
        assert set(result["data"].keys()) == expected_keys

    async def test_get_user_settings_other_denied(
        self, user_api, mock_session, sample_user, other_user
    ):
        """Settings should not be accessible by other users."""
        with pytest.raises(ForbiddenException):
            await user_api.get_user_settings(mock_session, sample_user.id, other_user)

    async def test_get_user_dashboard_not_found(
        self, user_api, mock_session, sample_user
    ):
        """Dashboard should raise NotFoundException when user not found."""
        # Mock entity to return None (user not found)
        user_api.user_entity.get_user_enriched.return_value = None

        with pytest.raises(NotFoundException, match="User not found"):
            await user_api.get_user_dashboard(mock_session, sample_user.id, sample_user)

        user_api.user_entity.get_user_enriched.assert_called_once()

    async def test_get_user_profile_not_found(
        self, user_api, mock_session, sample_user
    ):
        """Profile should raise NotFoundException when user not found."""
        # Mock entity to return None (user not found)
        user_api.user_entity.get_user_enriched.return_value = None

        with pytest.raises(NotFoundException, match="User not found"):
            await user_api.get_user_profile(mock_session, sample_user.id, sample_user)

        user_api.user_entity.get_user_enriched.assert_called_once()

    async def test_get_user_settings_not_found(
        self, user_api, mock_session, sample_user
    ):
        """Settings should raise NotFoundException when user not found."""
        # Mock entity to return None (user not found)
        user_api.user_entity.get_user_enriched.return_value = None

        with pytest.raises(NotFoundException, match="User not found"):
            await user_api.get_user_settings(mock_session, sample_user.id, sample_user)

        user_api.user_entity.get_user_enriched.assert_called_once()

    async def test_suspend_user_cascades_to_update_error(
        self, user_api, mock_session, sample_user, admin_user
    ):
        """Suspend user should handle update_user errors properly."""
        # Mock update_user to raise ValueError (user not found)
        user_api.user_entity.update_user.side_effect = ValueError("User not found")

        with pytest.raises(NotFoundException, match="User not found"):
            await user_api.suspend_user(mock_session, sample_user.id, admin_user)

        user_api.user_entity.update_user.assert_called_once()


# ============================================================
# Response Shaping Tests
# ============================================================


class TestResponseShaping:
    """Test response shaping and field filtering."""

    async def test_shape_response_removes_password(self, user_api, sample_user):
        """Response should never contain password fields."""
        user_dict = {
            "id": str(sample_user.id),
            "email": sample_user.email,
            "hashed_password": "secret_hash",
            "password": "plain_password",
        }

        result = user_api.shape_response(user_dict, sample_user, sample_user)

        assert "hashed_password" not in result["data"]
        assert "password" not in result["data"]
        assert result["data"]["email"] == sample_user.email

    async def test_shape_response_hides_email_from_others(
        self, user_api, sample_user, other_user
    ):
        """Email should be hidden from other users."""
        user_dict = {
            "id": str(sample_user.id),
            "email": sample_user.email,
            "username": sample_user.username,
            "display_name": sample_user.display_name,
        }

        result = user_api.shape_response(user_dict, other_user, sample_user)

        assert "email" not in result["data"]
        assert result["data"]["username"] == sample_user.username
        assert result["data"]["display_name"] == sample_user.display_name

    async def test_filter_fields_by_permission_level(
        self, user_api, sample_user, admin_user, other_user
    ):
        """Fields should be filtered based on permission level."""
        user_dict = {
            "id": str(sample_user.id),
            "email": sample_user.email,
            "username": sample_user.username,
            "is_active": sample_user.is_active,
            "is_superuser": sample_user.is_superuser,
            "created_at": sample_user.created_at.isoformat(),
        }

        # Owner sees most fields
        owner_result = user_api.shape_response(user_dict, sample_user, sample_user)
        assert owner_result["data"]["email"] == sample_user.email
        assert owner_result["data"]["is_active"] == sample_user.is_active

        # Admin sees all fields
        admin_result = user_api.shape_response(user_dict, admin_user, sample_user)
        assert admin_result["data"]["email"] == sample_user.email
        assert admin_result["data"]["is_superuser"] == sample_user.is_superuser
        assert admin_result["data"]["created_at"] == sample_user.created_at.isoformat()

        # Other users see limited fields
        other_result = user_api.shape_response(user_dict, other_user, sample_user)
        assert "email" not in other_result["data"]
        assert "is_active" not in other_result["data"]
        assert other_result["data"]["username"] == sample_user.username

    async def test_shape_response_handles_lists(
        self, user_api, sample_user, other_user
    ):
        """Response shaping should work with lists of users."""
        users_list = [
            {
                "id": str(uuid.uuid4()),
                "email": "user1@example.com",
                "username": "user1",
                "display_name": "User One",
            },
            {
                "id": str(uuid.uuid4()),
                "email": "user2@example.com",
                "username": "user2",
                "display_name": "User Two",
            },
        ]

        result = user_api.shape_response(users_list, other_user)

        assert len(result["data"]) == 2
        for user_data in result["data"]:
            assert "email" not in user_data
            assert user_data["username"] is not None

    async def test_shape_response_handles_none(self, user_api, sample_user):
        """Response shaping should handle None data."""
        result = user_api.shape_response(None, sample_user, sample_user)

        assert result["data"] is None

    async def test_get_visible_fields_owner(self, user_api, sample_user):
        """Owner should see owner-level fields."""
        visible_fields = user_api.get_visible_fields(sample_user, sample_user)

        expected_fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "display_name",
            "is_active",
            "timezone",
            "locale",
            "email_verified_at",
            "created_at",
            "updated_at",
        ]

        for field in expected_fields:
            assert field in visible_fields

    async def test_get_visible_fields_admin(self, user_api, sample_user, admin_user):
        """Admin should see all fields."""
        visible_fields = user_api.get_visible_fields(admin_user, sample_user)

        admin_fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "display_name",
            "is_active",
            "is_superuser",
            "timezone",
            "locale",
            "email_verified_at",
            "created_at",
            "updated_at",
        ]

        for field in admin_fields:
            assert field in visible_fields

    async def test_get_visible_fields_public(self, user_api, sample_user, other_user):
        """Other users should see only public fields."""
        visible_fields = user_api.get_visible_fields(other_user, sample_user)

        public_fields = ["id", "username", "display_name"]

        for field in public_fields:
            assert field in visible_fields

        # Should not include private fields
        private_fields = ["email", "is_active", "is_superuser", "created_at"]
        for field in private_fields:
            assert field not in visible_fields

    async def test_check_permissions_with_none_user(self, user_api):
        """Permission check should return False for None user."""
        result = await user_api.check_permissions("read", None)
        assert result is False

    async def test_check_permissions_unknown_operation(self, user_api, sample_user):
        """Permission check should return False for unknown operations."""
        result = await user_api.check_permissions("unknown_operation", sample_user)
        assert result is False

    async def test_check_permissions_create_all_users(self, user_api, sample_user):
        """Create permission should be allowed for all authenticated users."""
        result = await user_api.check_permissions("create", sample_user)
        assert result is True

    async def test_get_visible_fields_no_viewer(self, user_api, sample_user):
        """get_visible_fields should return empty list for no viewer."""
        visible_fields = user_api.get_visible_fields(None, sample_user)
        assert visible_fields == []

    async def test_get_visible_fields_no_target_user(self, user_api, sample_user):
        """get_visible_fields should work without target_user."""
        visible_fields = user_api.get_visible_fields(sample_user, None)
        # Should default to public fields since no target user info available
        public_fields = ["id", "username", "display_name"]
        for field in public_fields:
            assert field in visible_fields
