"""Tests for error paths and edge cases in UserService.

This module tests error handling paths that were previously uncovered:
- IntegrityError handling in create_user and update_user
- Password validation error paths
- Locale/username validation error paths
- Rate limiting errors
- Batch operation errors
"""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.users.models import User
from pattern_stack.features.users.schemas import UserCreate, UserUpdate
from pattern_stack.features.users.service import UserService
from pattern_stack.testing.base import BaseServiceTest


@pytest.mark.integration
@pytest.mark.postgres
class TestUserServiceErrorPaths(BaseServiceTest):
    """Test error handling in UserService operations."""

    @pytest.fixture
    def user_service(self) -> UserService:
        """Create a UserService instance."""
        return UserService()

    @pytest.mark.asyncio
    async def test_create_user_integrity_error_parsing(
        self, user_service: UserService
    ) -> None:
        """Test IntegrityError parsing in create_user for different databases."""
        mock_db = AsyncMock(spec=AsyncSession)

        # Mock the get_by_email and get_by_username to return None
        with (
            patch.object(user_service, "get_by_email", return_value=None),
            patch.object(user_service, "get_by_username", return_value=None),
        ):
            user_data = UserCreate(
                email="test@example.com",
                password="ValidPass123!",
                first_name="Test",
                last_name="User",
            )

            # Test PostgreSQL duplicate key error
            pg_error = IntegrityError(
                "statement",
                {},
                Exception(
                    'duplicate key value violates unique constraint "users_email_key"'
                ),
            )
            mock_db.commit = AsyncMock(side_effect=pg_error)
            mock_db.rollback = AsyncMock()
            mock_db.add = MagicMock()

            with pytest.raises(ValueError, match="User with this email already exists"):
                await user_service.create_user(mock_db, user_data)

            # Test MySQL duplicate entry error
            mysql_error = IntegrityError(
                "statement",
                {},
                Exception("Duplicate entry 'test@example.com' for key 'email'"),
            )
            mock_db.commit = AsyncMock(side_effect=mysql_error)

            with pytest.raises(ValueError, match="User with this email already exists"):
                await user_service.create_user(mock_db, user_data)

            # Test SQLite unique constraint error
            sqlite_error = IntegrityError(
                "statement", {}, Exception("UNIQUE constraint failed: users.username")
            )
            mock_db.commit = AsyncMock(side_effect=sqlite_error)

            user_data.username = "testuser"
            with pytest.raises(
                ValueError, match="User with this username already exists"
            ):
                await user_service.create_user(mock_db, user_data)

            # Test unparseable IntegrityError (should re-raise)
            unknown_error = IntegrityError(
                "statement", {}, Exception("Some unknown database error")
            )
            mock_db.commit = AsyncMock(side_effect=unknown_error)

            with pytest.raises(IntegrityError):
                await user_service.create_user(mock_db, user_data)

    @pytest.mark.asyncio
    async def test_update_user_integrity_error_parsing(
        self, user_service: UserService
    ) -> None:
        """Test IntegrityError parsing in update_user."""
        mock_db = AsyncMock(spec=AsyncSession)
        user_id = uuid.uuid4()

        # Create a mock user
        mock_user = MagicMock(spec=User)
        mock_user.id = user_id
        mock_user.email = "old@example.com"
        mock_user.username = "olduser"

        with (
            patch.object(user_service, "get_user", return_value=mock_user),
            patch.object(user_service, "get_by_email", return_value=None),
            patch.object(user_service, "get_by_username", return_value=None),
        ):
            update_data = UserUpdate(email="new@example.com")

            # Test duplicate email error
            email_error = IntegrityError(
                "statement",
                {},
                Exception(
                    'duplicate key value violates unique constraint "users_email_key"'
                ),
            )
            mock_db.commit = AsyncMock(side_effect=email_error)
            mock_db.rollback = AsyncMock()

            with pytest.raises(ValueError, match="User with this email already exists"):
                await user_service.update_user(mock_db, user_id, update_data)

    @pytest.mark.asyncio
    async def test_username_existence_check_edge_case(
        self, user_service: UserService
    ) -> None:
        """Test username existence check when username is empty string."""
        mock_db = AsyncMock(spec=AsyncSession)

        # get_by_username should return None for empty username
        result = await user_service.get_by_username(mock_db, "")
        assert result is None

        # Service handles None internally (service.py line 157)
        # This tests the edge case of empty string which is valid type but should return None

    @pytest.mark.asyncio
    async def test_rate_limiting_errors(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test rate limiting on sensitive operations."""
        # Create a test user
        user_data = UserCreate(
            email="ratelimit@example.com",
            password="ValidPass123!",
            first_name="Rate",
            last_name="Limited",
        )
        user = await user_service.create_user(db_session, user_data)

        # Test password change rate limiting
        with patch(
            "pattern_stack.features.users.service.rate_limit_check"
        ) as mock_rate_limit:
            # Simulate rate limit exceeded
            mock_rate_limit.return_value = (False, 0)

            with pytest.raises(ValueError, match="Too many password change attempts"):
                await user_service.change_password(
                    db_session, user.id, "ValidPass123!", "NewPass456!"
                )

        # Test account lock rate limiting
        with patch(
            "pattern_stack.features.users.service.rate_limit_check"
        ) as mock_rate_limit:
            mock_rate_limit.return_value = (False, 0)

            with pytest.raises(ValueError, match="Too many account lock attempts"):
                await user_service.lock_account(db_session, user.id)

        # Test account unlock rate limiting
        with patch(
            "pattern_stack.features.users.service.rate_limit_check"
        ) as mock_rate_limit:
            mock_rate_limit.return_value = (False, 0)

            with pytest.raises(ValueError, match="Too many account unlock attempts"):
                await user_service.unlock_account(db_session, user.id)

    @pytest.mark.asyncio
    async def test_batch_create_validation_errors(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test batch user creation with validation errors."""
        # Create an existing user
        existing_user_data = UserCreate(
            email="existing@example.com",
            password="ValidPass123!",
            first_name="Existing",
            last_name="User",
            username="existinguser",
        )
        await user_service.create_user(db_session, existing_user_data)

        # Try to create batch with duplicate email
        batch_data = [
            UserCreate(
                email="new1@example.com",
                password="ValidPass123!",
                first_name="New1",
                last_name="User",
            ),
            UserCreate(
                email="existing@example.com",  # Duplicate email
                password="ValidPass123!",
                first_name="New2",
                last_name="User",
            ),
        ]

        with pytest.raises(
            ValueError, match="User with email existing@example.com already exists"
        ):
            await user_service.create_users_batch(db_session, batch_data)

        # Try to create batch with duplicate username
        batch_data = [
            UserCreate(
                email="new3@example.com",
                password="ValidPass123!",
                first_name="New3",
                last_name="User",
                username="newuser",
            ),
            UserCreate(
                email="new4@example.com",
                password="ValidPass123!",
                first_name="New4",
                last_name="User",
                username="existinguser",  # Duplicate username
            ),
        ]

        with pytest.raises(
            ValueError, match="User with username existinguser already exists"
        ):
            await user_service.create_users_batch(db_session, batch_data)

    @pytest.mark.asyncio
    async def test_batch_update_validation_errors(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test batch user update with validation errors."""
        # Create test users
        user1 = await user_service.create_user(
            db_session,
            UserCreate(
                email="user1@example.com",
                password="ValidPass123!",
                first_name="User1",
                last_name="Test",
            ),
        )
        user2 = await user_service.create_user(
            db_session,
            UserCreate(
                email="user2@example.com",
                password="ValidPass123!",
                first_name="User2",
                last_name="Test",
            ),
        )

        # Try to update with non-existent user
        fake_id = uuid.uuid4()
        updates = [
            (user1.id, UserUpdate(first_name="Updated1")),
            (fake_id, UserUpdate(first_name="Updated2")),
        ]

        with pytest.raises(ValueError, match=f"User {fake_id} not found"):
            await user_service.update_users_batch(db_session, updates)

        # Try to update with conflicting emails
        updates = [
            (user1.id, UserUpdate(email="newemail@example.com")),
            (user2.id, UserUpdate(email="newemail@example.com")),  # Same email
        ]

        with pytest.raises(ValueError, match="already"):  # More flexible matching
            await user_service.update_users_batch(db_session, updates)


@pytest.mark.unit
class TestPasswordValidationErrors:
    """Test password validation error paths."""

    def test_password_validation_error_paths(self) -> None:
        """Test various password validation failures."""
        from pydantic import ValidationError

        from pattern_stack.features.users.schemas.input import UserCreate

        # Test password too short (handled by atoms.security.hashing)
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="test@example.com",
                password="short",  # Too short
                first_name="Test",
                last_name="User",
            )
        # Pydantic shows "String should have at least 8 characters" for min_length validation
        assert "at least 8 characters" in str(
            exc_info.value
        ) or "Password must be at least" in str(exc_info.value)

        # Test password missing required characters (if configured)
        with patch(
            "pattern_stack.atoms.security.hashing.validate_password_strength"
        ) as mock_validate:
            mock_validate.return_value = (
                False,
                ["Password must contain at least one uppercase letter"],
            )

            with pytest.raises(ValidationError) as exc_info:
                UserCreate(
                    email="test@example.com",
                    password="lowercase123",
                    first_name="Test",
                    last_name="User",
                )
            assert "Password must contain at least one uppercase letter" in str(
                exc_info.value
            )

    def test_locale_validation_error_path(self) -> None:
        """Test locale validation error."""
        from pydantic import ValidationError

        from pattern_stack.features.users.schemas.input import UserCreate

        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="test@example.com",
                password="ValidPass123!",
                first_name="Test",
                last_name="User",
                locale="invalid",  # Invalid locale format
            )
        assert "Invalid locale format" in str(exc_info.value)

    def test_timezone_validation_error_path(self) -> None:
        """Test timezone validation error."""
        from pydantic import ValidationError

        from pattern_stack.features.users.schemas.input import UserCreate

        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="test@example.com",
                password="ValidPass123!",
                first_name="Test",
                last_name="User",
                timezone="Invalid/Timezone",  # Invalid timezone
            )
        assert "Invalid timezone" in str(exc_info.value)

    def test_username_validation_error_paths(self) -> None:
        """Test username validation errors."""
        from pydantic import ValidationError

        from pattern_stack.features.users.schemas.input import UserCreate

        # Test username too short
        with pytest.raises(ValidationError):
            UserCreate(
                email="test@example.com",
                password="ValidPass123!",
                first_name="Test",
                last_name="User",
                username="ab",  # Too short (min 3 chars)
            )

        # Test username too long
        with pytest.raises(ValidationError):
            UserCreate(
                email="test@example.com",
                password="ValidPass123!",
                first_name="Test",
                last_name="User",
                username="a" * 51,  # Too long (max 50 chars)
            )

        # Test invalid characters in username
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="test@example.com",
                password="ValidPass123!",
                first_name="Test",
                last_name="User",
                username="user@name",  # Contains invalid character
            )
        assert "Username can only contain" in str(exc_info.value)
