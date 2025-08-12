"""Tests for User Entity in the molecules layer.

The User Entity composes multiple services from the features layer
to provide rich domain objects with business logic.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.users.models import User
from pattern_stack.features.users.schemas import UserCreate, UserUpdate
from pattern_stack.testing.base import BaseServiceTest


class TestUserEntity(BaseServiceTest):
    """Test suite for User Entity.

    The User Entity composes:
    - UserService (from features.users)
    - AuthService (from features.auth)
    - PermissionService (from features.permissions)
    """

    @pytest.fixture
    def user_entity_class(self) -> type:
        """Mock User Entity class for TDD."""
        from pattern_stack.molecules.entities.user import UserEntity
        return UserEntity

    @pytest.fixture
    def mock_user(self) -> User:
        """Create a mock user for testing."""
        return User(
            id=uuid.uuid4(),
            email="test@example.com",
            username="testuser",
            first_name="Test",
            last_name="User",
            display_name="Test User",
            hashed_password="hashed_password",
            is_active=True,
            email_verified_at=datetime.now(UTC),
            created_at=datetime.now(UTC),
        )

    # ============================================================
    # Initialization Tests
    # ============================================================

    @pytest.mark.unit
    async def test_entity_initialization(self, user_entity_class: type) -> None:
        """Test User Entity initialization with service composition."""
        entity = user_entity_class()

        assert entity is not None
        assert hasattr(entity, 'user_service')
        assert hasattr(entity, 'auth_service')
        assert hasattr(entity, 'permission_service')

    @pytest.mark.unit
    async def test_entity_with_custom_services(self, user_entity_class: type) -> None:
        """Test User Entity with custom service injection."""
        mock_user_service = MagicMock()
        mock_auth_service = MagicMock()

        entity = user_entity_class(
            user_service=mock_user_service,
            auth_service=mock_auth_service
        )

        assert entity.user_service is mock_user_service
        assert entity.auth_service is mock_auth_service

    # ============================================================
    # CRUD Operations Tests
    # ============================================================

    @pytest.mark.unit
    async def test_create_user_with_entity(
        self,
        user_entity_class: type,
        db: AsyncSession,
        mock_user: User
    ) -> None:
        """Test user creation through entity with service orchestration."""
        entity = user_entity_class()

        user_data = UserCreate(
            email="new@example.com",
            password="SecurePass123!",
            username="newuser",
            first_name="New",
            last_name="User"
        )

        with patch.object(entity.user_service, 'create_user', new_callable=AsyncMock) as mock_create:
            with patch.object(entity.auth_service, 'hash_password', return_value="hashed_pass") as mock_hash:
                with patch.object(entity.permission_service, 'assign_default_role', new_callable=AsyncMock) as mock_role:
                    mock_create.return_value = mock_user

                    result = await entity.create_user(db, user_data)

                    assert result.id == mock_user.id
                    assert result.email == mock_user.email
                    mock_hash.assert_called_once_with("SecurePass123!")
                    mock_create.assert_called_once()
                    mock_role.assert_called_once_with(db, mock_user.id)

    @pytest.mark.unit
    async def test_get_user_with_enrichment(
        self,
        user_entity_class: type,
        db: AsyncSession,
        mock_user: User
    ) -> None:
        """Test getting user with enriched data from multiple services."""
        entity = user_entity_class()
        user_id = mock_user.id

        with patch.object(entity.user_service, 'get_user', new_callable=AsyncMock) as mock_get:
            with patch.object(entity.permission_service, 'get_user_permissions', new_callable=AsyncMock) as mock_perms:
                with patch.object(entity.auth_service, 'get_active_sessions', new_callable=AsyncMock) as mock_sessions:
                    mock_get.return_value = mock_user
                    mock_perms.return_value = ["users.read", "users.write"]
                    mock_sessions.return_value = [{"id": "session1", "created_at": datetime.now(UTC)}]

                    result = await entity.get_user_enriched(db, user_id)

                    assert result["user"].id == mock_user.id
                    assert result["permissions"] == ["users.read", "users.write"]
                    assert len(result["active_sessions"]) == 1
                    mock_get.assert_called_once_with(db, user_id)
                    mock_perms.assert_called_once_with(db, user_id)
                    mock_sessions.assert_called_once_with(db, user_id)

    @pytest.mark.unit
    async def test_update_user_with_validation(
        self,
        user_entity_class: type,
        db: AsyncSession,
        mock_user: User
    ) -> None:
        """Test user update with business validation."""
        entity = user_entity_class()

        updates = UserUpdate(
            first_name="Updated",
            last_name="Name",
            timezone="America/New_York"
        )

        with patch.object(entity.user_service, 'get_user', new_callable=AsyncMock) as mock_get:
            with patch.object(entity.user_service, 'update_user', new_callable=AsyncMock) as mock_update:
                mock_get.return_value = mock_user
                updated_user = User(**mock_user.__dict__)
                updated_user.first_name = "Updated"
                updated_user.last_name = "Name"
                mock_update.return_value = updated_user

                result = await entity.update_user(db, mock_user.id, updates)

                assert result.first_name == "Updated"
                assert result.last_name == "Name"
                mock_get.assert_called_once_with(db, mock_user.id)
                mock_update.assert_called_once()

    @pytest.mark.unit
    async def test_delete_user_with_cascade(
        self,
        user_entity_class: type,
        db: AsyncSession,
        mock_user: User
    ) -> None:
        """Test user deletion with cascade operations."""
        entity = user_entity_class()

        with patch.object(entity.auth_service, 'revoke_all_tokens', new_callable=AsyncMock) as mock_revoke:
            with patch.object(entity.permission_service, 'remove_all_permissions', new_callable=AsyncMock) as mock_perms:
                with patch.object(entity.user_service, 'delete_user', new_callable=AsyncMock) as mock_delete:
                    mock_delete.return_value = True

                    result = await entity.delete_user(db, mock_user.id, cascade=True)

                    assert result is True
                    mock_revoke.assert_called_once_with(db, mock_user.id)
                    mock_perms.assert_called_once_with(db, mock_user.id)
                    mock_delete.assert_called_once_with(db, mock_user.id)

    # ============================================================
    # Business Logic Tests
    # ============================================================

    @pytest.mark.unit
    def test_calculate_age(self, user_entity_class: type, mock_user: User) -> None:
        """Test age calculation business logic."""
        entity = user_entity_class()
        mock_user.birth_date = datetime.now(UTC) - timedelta(days=365 * 25)

        age = entity.calculate_age(mock_user)

        assert age == 25

    @pytest.mark.unit
    def test_get_full_name(self, user_entity_class: type, mock_user: User) -> None:
        """Test full name formatting."""
        entity = user_entity_class()

        full_name = entity.get_full_name(mock_user)

        assert full_name == "Test User"

    @pytest.mark.unit
    def test_is_premium_user(self, user_entity_class: type, mock_user: User) -> None:
        """Test premium status check."""
        entity = user_entity_class()

        # Test non-premium user
        mock_user.subscription_tier = "free"
        assert entity.is_premium_user(mock_user) is False

        # Test premium user
        mock_user.subscription_tier = "premium"
        assert entity.is_premium_user(mock_user) is True

    @pytest.mark.unit
    def test_get_profile_completeness(self, user_entity_class: type, mock_user: User) -> None:
        """Test profile completeness calculation."""
        entity = user_entity_class()

        # Full profile
        completeness = entity.get_profile_completeness(mock_user)
        assert completeness >= 80

        # Incomplete profile
        mock_user.bio = None
        mock_user.avatar_url = None
        completeness = entity.get_profile_completeness(mock_user)
        assert completeness < 80

    # ============================================================
    # Security Operations Tests
    # ============================================================

    @pytest.mark.unit
    async def test_authenticate_user(
        self,
        user_entity_class: type,
        db: AsyncSession,
        mock_user: User
    ) -> None:
        """Test user authentication through entity."""
        entity = user_entity_class()

        with patch.object(entity.user_service, 'get_user_by_email', new_callable=AsyncMock) as mock_get:
            with patch.object(entity.auth_service, 'verify_password', return_value=True) as mock_verify:
                with patch.object(entity.auth_service, 'create_session', new_callable=AsyncMock) as mock_session:
                    mock_get.return_value = mock_user
                    mock_session.return_value = {"token": "jwt_token", "refresh": "refresh_token"}

                    result = await entity.authenticate_user(
                        db,
                        email="test@example.com",
                        password="password123"
                    )

                    assert result["user"].id == mock_user.id
                    assert result["token"] == "jwt_token"
                    assert result["refresh"] == "refresh_token"
                    mock_verify.assert_called_once_with("password123", mock_user.hashed_password)

    @pytest.mark.unit
    async def test_change_password(
        self,
        user_entity_class: type,
        db: AsyncSession,
        mock_user: User
    ) -> None:
        """Test password change with validation."""
        entity = user_entity_class()

        with patch.object(entity.user_service, 'get_user', new_callable=AsyncMock) as mock_get:
            with patch.object(entity.auth_service, 'verify_password', return_value=True) as mock_verify:
                with patch.object(entity.auth_service, 'hash_password', return_value="new_hashed") as mock_hash:
                    with patch.object(entity.user_service, 'update_user', new_callable=AsyncMock) as mock_update:
                        mock_get.return_value = mock_user

                        result = await entity.change_password(
                            db,
                            user_id=mock_user.id,
                            current_password="old_pass",
                            new_password="new_pass"
                        )

                        assert result is True
                        mock_verify.assert_called_once_with("old_pass", mock_user.hashed_password)
                        mock_hash.assert_called_once_with("new_pass")

    # ============================================================
    # Permission Operations Tests
    # ============================================================

    @pytest.mark.unit
    async def test_check_user_permission(
        self,
        user_entity_class: type,
        db: AsyncSession,
        mock_user: User
    ) -> None:
        """Test permission checking through entity."""
        entity = user_entity_class()

        with patch.object(entity.permission_service, 'user_has_permission', new_callable=AsyncMock) as mock_check:
            mock_check.return_value = True

            result = await entity.check_permission(db, mock_user.id, "users.delete")

            assert result is True
            mock_check.assert_called_once_with(db, mock_user.id, "users.delete")

    @pytest.mark.unit
    async def test_get_user_roles(
        self,
        user_entity_class: type,
        db: AsyncSession,
        mock_user: User
    ) -> None:
        """Test getting user roles."""
        entity = user_entity_class()

        with patch.object(entity.permission_service, 'get_user_roles', new_callable=AsyncMock) as mock_roles:
            mock_roles.return_value = ["user", "moderator"]

            result = await entity.get_user_roles(db, mock_user.id)

            assert result == ["user", "moderator"]
            mock_roles.assert_called_once_with(db, mock_user.id)

    # ============================================================
    # Error Handling Tests
    # ============================================================

    @pytest.mark.unit
    async def test_get_nonexistent_user(
        self,
        user_entity_class: type,
        db: AsyncSession
    ) -> None:
        """Test handling of nonexistent user."""
        entity = user_entity_class()
        user_id = uuid.uuid4()

        with patch.object(entity.user_service, 'get_user', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = None

            result = await entity.get_user_enriched(db, user_id)

            assert result is None
            mock_get.assert_called_once_with(db, user_id)

    @pytest.mark.unit
    async def test_authenticate_invalid_credentials(
        self,
        user_entity_class: type,
        db: AsyncSession,
        mock_user: User
    ) -> None:
        """Test authentication with invalid credentials."""
        entity = user_entity_class()

        with patch.object(entity.user_service, 'get_user_by_email', new_callable=AsyncMock) as mock_get:
            with patch.object(entity.auth_service, 'verify_password', return_value=False) as mock_verify:
                mock_get.return_value = mock_user

                with pytest.raises(ValueError, match="Invalid credentials"):
                    await entity.authenticate_user(
                        db,
                        email="test@example.com",
                        password="wrong_password"
                    )

    @pytest.mark.unit
    async def test_create_duplicate_user(
        self,
        user_entity_class: type,
        db: AsyncSession
    ) -> None:
        """Test handling duplicate user creation."""
        entity = user_entity_class()

        user_data = UserCreate(
            email="duplicate@example.com",
            password="Pass123!",
            username="duplicate"
        )

        with patch.object(entity.user_service, 'create_user', new_callable=AsyncMock) as mock_create:
            from sqlalchemy.exc import IntegrityError
            mock_create.side_effect = IntegrityError("duplicate", "params", "orig")

            with pytest.raises(ValueError, match="already exists"):
                await entity.create_user(db, user_data)
