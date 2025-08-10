"""Tests for User model structure and behavior."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.users.models import User
from pattern_stack.testing.base import BaseServiceTest


@pytest.mark.unit
class TestUserModel:
    """Test User model structure and constraints."""

    async def test_user_table_name(self) -> None:
        """Test that User model has correct table name."""
        assert User.__tablename__ == "users"

    async def test_user_has_required_fields(self) -> None:
        """Test that User model has all required fields."""
        # Core identity fields
        assert hasattr(User, "email")
        assert hasattr(User, "username")
        assert hasattr(User, "first_name")
        assert hasattr(User, "last_name")
        assert hasattr(User, "display_name")

        # Security fields
        assert hasattr(User, "hashed_password")
        assert hasattr(User, "is_active")
        assert hasattr(User, "is_superuser")

        # Account state fields
        assert hasattr(User, "email_verified_at")
        assert hasattr(User, "locked_at")
        assert hasattr(User, "password_changed_at")

        # Preference fields
        assert hasattr(User, "timezone")
        assert hasattr(User, "locale")

        # Mixin fields
        assert hasattr(User, "id")
        assert hasattr(User, "created_at")
        assert hasattr(User, "updated_at")
        assert hasattr(User, "deleted_at")

    async def test_user_default_values(self) -> None:
        """Test that User model has correct default values."""
        user = User(
            email="test@example.com",
            first_name="Test",
            last_name="User",
            hashed_password="hashed",
        )

        assert user.is_active is True
        assert user.is_superuser is False
        assert user.timezone == "UTC"
        assert user.locale == "en-US"
        assert user.email_verified_at is None
        assert user.locked_at is None
        assert user.username is None
        assert user.display_name is None

    async def test_user_id_is_uuid(self) -> None:
        """Test that User ID is a UUID."""
        user = User(
            email="test@example.com",
            first_name="Test",
            last_name="User",
            hashed_password="hashed",
        )

        assert isinstance(user.id, uuid.UUID)

    async def test_user_repr(self) -> None:
        """Test User string representation."""
        user = User(
            email="repr@example.com",
            first_name="Repr",
            last_name="Test",
            hashed_password="hash",
        )

        repr_str = repr(user)
        assert "User" in repr_str
        assert str(user.id) in repr_str

    async def test_user_str(self) -> None:
        """Test User human-readable string."""
        user = User(
            email="str@example.com",
            first_name="Str",
            last_name="Test",
            hashed_password="hash",
        )

        str_repr = str(user)
        assert "User" in str_repr
        assert str(user.id) in str_repr


@pytest.mark.integration
class TestUserModelDatabase(BaseServiceTest):
    """Test User model database operations."""

    async def test_user_creation_in_database(self, db_session: AsyncSession) -> None:
        """Test creating a User in the database."""
        user = User(
            email="test@example.com",
            username="testuser",
            first_name="Test",
            last_name="User",
            display_name="Test User",
            hashed_password="$2b$12$test_hash",
            timezone="America/New_York",
            locale="en-US",
        )

        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        assert user.id is not None
        assert user.created_at is not None
        assert user.updated_at is not None
        assert user.email == "test@example.com"
        assert user.username == "testuser"
        assert user.first_name == "Test"
        assert user.last_name == "User"

    async def test_email_unique_constraint(self, db_session: AsyncSession) -> None:
        """Test that email has a unique constraint."""
        user1 = User(
            email="duplicate@example.com",
            first_name="User",
            last_name="One",
            hashed_password="hash1",
        )
        user2 = User(
            email="duplicate@example.com",
            first_name="User",
            last_name="Two",
            hashed_password="hash2",
        )

        db_session.add(user1)
        await db_session.commit()

        db_session.add(user2)
        with pytest.raises(IntegrityError):
            await db_session.commit()

    async def test_username_unique_constraint(self, db_session: AsyncSession) -> None:
        """Test that username has a unique constraint when not null."""
        user1 = User(
            email="user1@example.com",
            username="duplicate_username",
            first_name="User",
            last_name="One",
            hashed_password="hash1",
        )
        user2 = User(
            email="user2@example.com",
            username="duplicate_username",
            first_name="User",
            last_name="Two",
            hashed_password="hash2",
        )

        db_session.add(user1)
        await db_session.commit()

        db_session.add(user2)
        with pytest.raises(IntegrityError):
            await db_session.commit()

    async def test_username_can_be_null(self, db_session: AsyncSession) -> None:
        """Test that username can be null for multiple users."""
        user1 = User(
            email="user1@example.com",
            username=None,
            first_name="User",
            last_name="One",
            hashed_password="hash1",
        )
        user2 = User(
            email="user2@example.com",
            username=None,
            first_name="User",
            last_name="Two",
            hashed_password="hash2",
        )

        db_session.add(user1)
        db_session.add(user2)
        await db_session.commit()

        # Both users should be created successfully with null usernames
        assert user1.id is not None
        assert user2.id is not None
        assert user1.username is None
        assert user2.username is None

    async def test_timestamp_mixin_behavior(self, db_session: AsyncSession) -> None:
        """Test that TimestampMixin works correctly."""
        user = User(
            email="timestamp@example.com",
            first_name="Time",
            last_name="Stamp",
            hashed_password="hash",
        )

        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        assert user.created_at is not None
        assert user.updated_at is not None
        assert user.created_at <= user.updated_at

        # Update the user
        original_updated = user.updated_at
        user.first_name = "Updated"
        await db_session.commit()
        await db_session.refresh(user)

        assert user.updated_at > original_updated

    async def test_soft_delete_mixin_behavior(self, db_session: AsyncSession) -> None:
        """Test that SoftDeleteMixin works correctly."""
        user = User(
            email="delete@example.com",
            first_name="Delete",
            last_name="Me",
            hashed_password="hash",
        )

        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        assert user.deleted_at is None

        # Soft delete the user
        user.soft_delete()
        await db_session.commit()
        await db_session.refresh(user)

        assert user.deleted_at is not None
        assert isinstance(user.deleted_at, datetime)  # type: ignore[unreachable]

        # User should still exist in database
        result = await db_session.execute(select(User).where(User.id == user.id))
        db_user = result.scalar_one_or_none()
        assert db_user is not None
        assert db_user.deleted_at is not None

    async def test_password_changed_at_field(self, db_session: AsyncSession) -> None:
        """Test password_changed_at field behavior."""
        now = datetime.now(UTC)
        user = User(
            email="password@example.com",
            first_name="Pass",
            last_name="Word",
            hashed_password="initial_hash",
            password_changed_at=now,
        )

        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        assert user.password_changed_at == now

    async def test_account_state_fields(self, db_session: AsyncSession) -> None:
        """Test email_verified_at and locked_at fields."""
        now = datetime.now(UTC)
        user = User(
            email="state@example.com",
            first_name="State",
            last_name="Test",
            hashed_password="hash",
            email_verified_at=now,
            locked_at=now,
        )

        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        assert user.email_verified_at == now
        assert user.locked_at == now
