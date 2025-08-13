"""Tests for User Entity in the molecules layer.

The User Entity composes multiple services from the features layer
to provide rich domain objects with business logic.
"""

import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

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
        assert hasattr(entity, "user_service")
        assert hasattr(entity, "auth_service")
        assert hasattr(entity, "permission_service")

    @pytest.mark.unit
    async def test_entity_with_custom_services(self, user_entity_class: type) -> None:
        """Test User Entity with custom service injection."""
        mock_user_service = MagicMock()
        mock_auth_service = MagicMock()

        entity = user_entity_class(
            user_service=mock_user_service, auth_service=mock_auth_service
        )

        assert entity.user_service is mock_user_service
        assert entity.auth_service is mock_auth_service

    # ============================================================
    # CRUD Operations Tests
    # ============================================================

    @pytest.mark.unit
    async def test_create_user_with_entity(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test user creation through entity with service orchestration."""
        entity = user_entity_class()

        user_data = UserCreate(
            email="new@example.com",
            password="SecurePass123!",
            username="newuser",
            first_name="New",
            last_name="User",
        )

        with (
            patch.object(
                entity.user_service, "create_user", new_callable=AsyncMock
            ) as mock_create,
            patch.object(
                entity.permission_service,
                "assign_default_role",
                new_callable=AsyncMock,
            ) as mock_role,
        ):
            mock_create.return_value = mock_user
            db = MagicMock()

            result = await entity.create_user(db, user_data)

            assert result.id == mock_user.id
            assert result.email == mock_user.email
            # UserService handles password hashing internally
            mock_create.assert_called_once_with(db, user_data)
            mock_role.assert_called_once_with(db, mock_user.id)

    @pytest.mark.unit
    async def test_get_user_with_enrichment(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test getting user with enriched data from multiple services."""
        entity = user_entity_class()
        user_id = mock_user.id
        db = MagicMock()

        with (
            patch.object(
                entity.user_service, "get_user", new_callable=AsyncMock
            ) as mock_get,
            patch.object(
                entity.permission_service,
                "get_user_permissions",
                new_callable=AsyncMock,
            ) as mock_perms,
        ):
            mock_get.return_value = mock_user
            mock_perms.return_value = ["users.read", "users.write"]

            result = await entity.get_user_enriched(db, user_id)

            assert result["user"].id == mock_user.id
            assert result["permissions"] == ["users.read", "users.write"]
            assert result["active_sessions"] == []  # Stubbed to empty list
            mock_get.assert_called_once_with(db, user_id)
            mock_perms.assert_called_once_with(db, user_id)

    @pytest.mark.unit
    async def test_update_user_with_validation(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test user update with business validation."""
        entity = user_entity_class()
        db = MagicMock()

        updates = UserUpdate(
            first_name="Updated", last_name="Name", timezone="America/New_York"
        )

        with (
            patch.object(
                entity.user_service, "get_user", new_callable=AsyncMock
            ) as mock_get,
            patch.object(
                entity.user_service, "update_user", new_callable=AsyncMock
            ) as mock_update,
        ):
            mock_get.return_value = mock_user
            # Create a new user instance with updated fields
            updated_user = MagicMock(spec=User)
            updated_user.id = mock_user.id
            updated_user.email = mock_user.email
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
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test user deletion with cascade operations."""
        entity = user_entity_class()
        db = MagicMock()

        with (
            patch.object(
                entity.permission_service,
                "remove_all_permissions",
                new_callable=AsyncMock,
            ) as mock_perms,
            patch.object(
                entity.user_service, "delete_user", new_callable=AsyncMock
            ) as mock_delete,
        ):
            mock_delete.return_value = True

            result = await entity.delete_user(db, mock_user.id, cascade=True)

            assert result is True
            # revoke_all_tokens is stubbed out, not called
            mock_perms.assert_called_once_with(db, mock_user.id)
            mock_delete.assert_called_once_with(db, mock_user.id)

    # ============================================================
    # Business Logic Tests
    # ============================================================

    @pytest.mark.unit
    def test_calculate_age(self, user_entity_class: type, mock_user: User) -> None:
        """Test age calculation business logic."""
        entity = user_entity_class()
        today = datetime.now(UTC).date()
        # Set birth date to exactly 25 years ago
        mock_user.birth_date = today.replace(year=today.year - 25)  # type: ignore[attr-defined]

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
        mock_user.subscription_tier = "free"  # type: ignore[attr-defined]
        assert entity.is_premium_user(mock_user) is False

        # Test premium user
        mock_user.subscription_tier = "premium"  # type: ignore[attr-defined]
        assert entity.is_premium_user(mock_user) is True

    @pytest.mark.unit
    def test_get_profile_completeness(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test profile completeness calculation."""
        entity = user_entity_class()

        # Full profile (mock_user has most fields set)
        completeness = entity.get_profile_completeness(mock_user)
        assert completeness >= 70  # Adjusted for actual available fields

        # Incomplete profile
        # These attributes don't exist on the User model but are set dynamically for testing
        mock_user.display_name = None
        mock_user.timezone = None  # type: ignore[assignment]
        completeness = entity.get_profile_completeness(mock_user)
        assert completeness < 70

    # ============================================================
    # Security Operations Tests
    # ============================================================

    @pytest.mark.unit
    async def test_authenticate_user(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test user authentication through entity."""
        entity = user_entity_class()
        db = MagicMock()

        with (
            patch.object(
                entity.user_service, "get_by_email", new_callable=AsyncMock
            ) as mock_get,
            patch(
                "pattern_stack.molecules.entities.user.verify_password",
                return_value=True,
            ) as mock_verify,
        ):
            mock_get.return_value = mock_user
            mock_user.is_active = True

            result = await entity.authenticate_user(
                db, email="test@example.com", password="password123"
            )

            assert result["user"].id == mock_user.id
            assert result["token"] == "jwt_token_stub"  # Stubbed value
            assert result["refresh"] == "refresh_token_stub"  # Stubbed value
            mock_verify.assert_called_once_with(
                "password123", mock_user.hashed_password
            )

    @pytest.mark.unit
    async def test_change_password(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test password change with validation."""
        entity = user_entity_class()
        db = MagicMock()

        with patch.object(
            entity.user_service, "change_password", new_callable=AsyncMock
        ) as mock_change:
            mock_change.return_value = True

            result = await entity.change_password(
                db,
                user_id=mock_user.id,
                current_password="OldPass123!",
                new_password="NewPass456!",
            )

            assert result is True
            # UserService handles password verification and hashing internally
            mock_change.assert_called_once_with(
                db, mock_user.id, "OldPass123!", "NewPass456!"
            )

    # ============================================================
    # Permission Operations Tests
    # ============================================================

    @pytest.mark.unit
    async def test_check_user_permission(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test permission checking through entity."""
        entity = user_entity_class()
        db = MagicMock()

        with patch.object(
            entity.permission_service, "user_has_permission", new_callable=AsyncMock
        ) as mock_check:
            mock_check.return_value = True

            result = await entity.check_permission(db, mock_user.id, "users.delete")

            assert result is True
            mock_check.assert_called_once_with(db, mock_user.id, "users.delete")

    @pytest.mark.unit
    async def test_get_user_roles(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test getting user roles."""
        entity = user_entity_class()
        db = MagicMock()

        with patch.object(
            entity.permission_service, "get_user_roles", new_callable=AsyncMock
        ) as mock_roles:
            mock_roles.return_value = ["user", "moderator"]

            result = await entity.get_user_roles(db, mock_user.id)

            assert result == ["user", "moderator"]
            mock_roles.assert_called_once_with(db, mock_user.id)

    # ============================================================
    # Error Handling Tests
    # ============================================================

    @pytest.mark.unit
    async def test_get_nonexistent_user(self, user_entity_class: type) -> None:
        """Test handling of nonexistent user."""
        entity = user_entity_class()
        user_id = uuid.uuid4()
        db = MagicMock()

        with patch.object(
            entity.user_service, "get_user", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = None

            result = await entity.get_user_enriched(db, user_id)

            assert result is None
            mock_get.assert_called_once_with(db, user_id)

    @pytest.mark.unit
    async def test_authenticate_invalid_credentials(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test authentication with invalid credentials."""
        entity = user_entity_class()
        db = MagicMock()

        with (
            patch.object(
                entity.user_service, "get_by_email", new_callable=AsyncMock
            ) as mock_get,
            patch(
                "pattern_stack.molecules.entities.user.verify_password",
                return_value=False,
            ),
        ):
            mock_get.return_value = mock_user

            with pytest.raises(ValueError, match="Invalid credentials"):
                await entity.authenticate_user(
                    db, email="test@example.com", password="wrong_password"
                )

    @pytest.mark.unit
    async def test_create_duplicate_user(self, user_entity_class: type) -> None:
        """Test handling duplicate user creation."""
        entity = user_entity_class()
        db = AsyncMock()  # Use AsyncMock to handle await rollback()

        user_data = UserCreate(
            email="duplicate@example.com",
            password="Pass123!",
            username="duplicate",
            first_name="Duplicate",
            last_name="User",
        )

        with patch.object(
            entity.user_service, "create_user", new_callable=AsyncMock
        ) as mock_create:
            from sqlalchemy.exc import IntegrityError

            # Create IntegrityError with email in the orig message
            # Simulate a PostgreSQL duplicate key error
            orig_error = Exception(
                'duplicate key value violates unique constraint "users_email_key"'
            )
            error = IntegrityError("duplicate", "params", orig_error)
            mock_create.side_effect = error

            with pytest.raises(ValueError, match="email already exists"):
                await entity.create_user(db, user_data)

    @pytest.mark.unit
    async def test_create_user_with_invalid_email(
        self, user_entity_class: type
    ) -> None:
        """Test user creation with invalid email."""
        entity = user_entity_class()
        db = MagicMock()

        # Pydantic validates email at schema level, so we need to mock the service call
        with (
            patch.object(entity.user_service, "create_user", new_callable=AsyncMock),
            patch(
                "pattern_stack.molecules.entities.user.validate_email",
                side_effect=Exception("The email address is not valid."),
            ),
        ):
            user_data = MagicMock()
            user_data.email = "invalid-email"
            user_data.password = "ValidPass123!"

            with pytest.raises(ValueError, match="Invalid email format"):
                await entity.create_user(db, user_data)

    @pytest.mark.unit
    async def test_create_user_with_weak_password(
        self, user_entity_class: type
    ) -> None:
        """Test user creation with weak password."""
        entity = user_entity_class()
        db = MagicMock()

        # Mock to bypass Pydantic validation
        user_data = MagicMock()
        user_data.email = "test@example.com"
        user_data.password = "weak"  # Weak password

        with pytest.raises(ValueError, match="Password validation failed"):
            await entity.create_user(db, user_data)

    @pytest.mark.unit
    async def test_update_user_with_invalid_email(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test user update with invalid email."""
        entity = user_entity_class()
        db = MagicMock()

        # Mock to bypass Pydantic validation
        updates = MagicMock()
        updates.email = "invalid-email"

        with patch.object(
            entity.user_service, "get_user", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = mock_user

            with pytest.raises(ValueError, match="Invalid email format"):
                await entity.update_user(db, mock_user.id, updates)

    @pytest.mark.unit
    async def test_update_nonexistent_user(self, user_entity_class: type) -> None:
        """Test updating a user that doesn't exist."""
        entity = user_entity_class()
        db = MagicMock()
        user_id = uuid.uuid4()

        updates = UserUpdate(first_name="Updated")

        with patch.object(
            entity.user_service, "get_user", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = None

            with pytest.raises(ValueError, match="not found"):
                await entity.update_user(db, user_id, updates)

    @pytest.mark.unit
    async def test_change_password_with_weak_new_password(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test password change with weak new password."""
        entity = user_entity_class()
        db = MagicMock()

        with pytest.raises(ValueError, match="New password validation failed"):
            await entity.change_password(
                db,
                user_id=mock_user.id,
                current_password="OldPass123!",
                new_password="weak",  # Weak password
            )

    @pytest.mark.unit
    async def test_change_password_with_incorrect_current(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test password change with incorrect current password."""
        entity = user_entity_class()
        db = MagicMock()

        with patch.object(
            entity.user_service, "change_password", new_callable=AsyncMock
        ) as mock_change:
            mock_change.side_effect = ValueError("Current password is incorrect")

            with pytest.raises(ValueError, match="Current password is incorrect"):
                await entity.change_password(
                    db,
                    user_id=mock_user.id,
                    current_password="WrongPass123!",
                    new_password="NewPass456!",
                )

    @pytest.mark.unit
    async def test_authenticate_user_invalid_email(
        self, user_entity_class: type
    ) -> None:
        """Test authentication with invalid email format."""
        entity = user_entity_class()
        db = MagicMock()

        with pytest.raises(ValueError, match="Invalid credentials"):
            await entity.authenticate_user(
                db, email="invalid-email", password="password123"
            )

    @pytest.mark.unit
    async def test_authenticate_user_not_found(self, user_entity_class: type) -> None:
        """Test authentication when user not found."""
        entity = user_entity_class()
        db = MagicMock()

        with patch.object(
            entity.user_service, "get_by_email", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = None

            with pytest.raises(ValueError, match="Invalid credentials"):
                await entity.authenticate_user(
                    db, email="notfound@example.com", password="password123"
                )

    @pytest.mark.unit
    async def test_authenticate_inactive_user(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test authentication with inactive account."""
        entity = user_entity_class()
        db = MagicMock()

        with (
            patch.object(
                entity.user_service, "get_by_email", new_callable=AsyncMock
            ) as mock_get,
            patch(
                "pattern_stack.molecules.entities.user.verify_password",
                return_value=True,
            ),
        ):
            mock_user.is_active = False
            mock_get.return_value = mock_user

            with pytest.raises(ValueError, match="Account is inactive"):
                await entity.authenticate_user(
                    db, email="test@example.com", password="password123"
                )

    @pytest.mark.unit
    def test_calculate_age_no_birth_date(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test age calculation when birth_date is not set."""
        entity = user_entity_class()
        mock_user.birth_date = None  # type: ignore[attr-defined]

        age = entity.calculate_age(mock_user)
        assert age is None

    @pytest.mark.unit
    def test_calculate_age_future_birthday(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test age calculation when birthday hasn't occurred this year."""
        entity = user_entity_class()
        today = datetime.now(UTC).date()

        # Set birth date to 25 years ago but birthday later this year
        mock_user.birth_date = today.replace(year=today.year - 25, month=12, day=31)  # type: ignore[attr-defined]

        # If today is before December 31, age should be 24, not 25
        if today.month < 12 or (today.month == 12 and today.day < 31):
            age = entity.calculate_age(mock_user)
            assert age == 24

    @pytest.mark.unit
    def test_is_premium_user_no_tier(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test premium check when subscription_tier is not set."""
        entity = user_entity_class()
        # Create a mock without subscription_tier attribute
        mock_user_no_tier = MagicMock(spec=User)

        assert entity.is_premium_user(mock_user_no_tier) is False

    @pytest.mark.unit
    def test_get_full_name_variations(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test full name with various field combinations."""
        entity = user_entity_class()

        # Empty first/last name, has display name
        mock_user.first_name = ""
        mock_user.last_name = ""
        assert entity.get_full_name(mock_user) == "Test User"

        # No names at all, fallback to username
        mock_user.display_name = None
        assert entity.get_full_name(mock_user) == "testuser"

        # No names or username, fallback to email
        mock_user.username = None
        assert entity.get_full_name(mock_user) == "test@example.com"

    @pytest.mark.unit
    async def test_get_user_enriched_with_permission_error(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test enriched data when permission service fails."""
        entity = user_entity_class()
        db = MagicMock()

        with (
            patch.object(
                entity.user_service, "get_user", new_callable=AsyncMock
            ) as mock_get,
            patch.object(
                entity.permission_service,
                "get_user_permissions",
                new_callable=AsyncMock,
            ) as mock_perms,
        ):
            mock_get.return_value = mock_user
            mock_perms.side_effect = Exception("Permission service error")

            result = await entity.get_user_enriched(db, mock_user.id)

            # Should still return data but with empty permissions
            assert result["user"].id == mock_user.id
            assert result["permissions"] == []

    @pytest.mark.unit
    def test_calculate_account_age_no_created_at(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test account age calculation when created_at is not set."""
        entity = user_entity_class()
        mock_user.created_at = None

        age_days = entity._calculate_account_age_days(mock_user)
        assert age_days == 0

    @pytest.mark.unit
    async def test_delete_user_without_cascade(
        self, user_entity_class: type, mock_user: User
    ) -> None:
        """Test user deletion without cascade."""
        entity = user_entity_class()
        db = MagicMock()

        with (
            patch.object(
                entity.permission_service,
                "remove_all_permissions",
                new_callable=AsyncMock,
            ) as mock_perms,
            patch.object(
                entity.user_service, "delete_user", new_callable=AsyncMock
            ) as mock_delete,
        ):
            mock_delete.return_value = True

            result = await entity.delete_user(db, mock_user.id, cascade=False)

            assert result is True
            # Should NOT call remove_all_permissions when cascade=False
            mock_perms.assert_not_called()
            mock_delete.assert_called_once_with(db, mock_user.id)

    @pytest.mark.unit
    async def test_create_user_with_generic_integrity_error(
        self, user_entity_class: type
    ) -> None:
        """Test user creation with unhandled IntegrityError."""
        entity = user_entity_class()
        db = AsyncMock()

        user_data = UserCreate(
            email="test@example.com",
            password="ValidPass123!",
            username="testuser",
            first_name="Test",
            last_name="User",
        )

        with patch.object(
            entity.user_service, "create_user", new_callable=AsyncMock
        ) as mock_create:
            from sqlalchemy.exc import IntegrityError

            # Create IntegrityError with unrecognized constraint
            error = IntegrityError(
                "unknown", "params", Exception("some_other_constraint")
            )
            mock_create.side_effect = error

            with pytest.raises(
                ValueError, match="Unable to create user due to data conflict"
            ):
                await entity.create_user(db, user_data)
