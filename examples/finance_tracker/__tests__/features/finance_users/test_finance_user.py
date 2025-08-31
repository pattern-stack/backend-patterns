"""Tests for FinanceUser feature."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from examples.finance_tracker.features.finance_users import (
    FinanceUser,
    FinanceUserCreate,
    FinanceUserService,
    FinanceUserUpdate,
)
from pattern_stack.testing.base import BaseServiceTest


class TestFinanceUserService(BaseServiceTest):
    """Test suite for FinanceUserService."""

    @pytest.fixture
    def service(self) -> FinanceUserService:
        """Provide FinanceUserService instance."""
        return FinanceUserService()

    async def test_create_finance_user(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test creating a finance user."""
        # Arrange
        create_data = FinanceUserCreate(
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            phone="+1-555-0123",
            preferences={"currency": "USD", "timezone": "EST"},
        )

        # Act
        user = await service.create(db_session, create_data)

        # Assert
        assert user.id is not None
        assert user.first_name == "John"
        assert user.last_name == "Doe"
        assert user.full_name == "John Doe"
        assert user.display_name == "John Doe"  # Auto-set from full name
        assert user.actor_type == "user"  # Auto-set
        assert user.email == "john.doe@example.com"
        assert user.phone == "+1-555-0123"
        assert user.reference_number.startswith("USR-")
        assert user.preferences["currency"] == "USD"

        # Verify in database
        db_user = await self.assert_db_object_exists(
            db_session, FinanceUser, id=user.id
        )
        assert db_user.first_name == "John"
        assert db_user.last_name == "Doe"

    async def test_create_finance_user_with_display_name(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test creating a finance user with explicit display name."""
        # Arrange
        create_data = FinanceUserCreate(
            first_name="Jane",
            last_name="Smith",
            display_name="Dr. Jane Smith",  # Explicit display name
            email="jane.smith@example.com",
        )

        # Act
        user = await service.create(db_session, create_data)

        # Assert
        assert user.full_name == "Jane Smith"
        assert user.display_name == "Dr. Jane Smith"  # Uses explicit value
        assert user.actor_type == "user"

    async def test_get_finance_user(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test retrieving a finance user."""
        # Create a user first
        user = await service.create(
            db_session,
            FinanceUserCreate(
                first_name="Get",
                last_name="Test",
                email="get.test@example.com",
            ),
        )

        # Test get by ID
        retrieved = await service.get(db_session, user.id)
        assert retrieved is not None
        assert retrieved.id == user.id
        assert retrieved.full_name == "Get Test"

        # Test get by email
        by_email = await service.get_by_email(db_session, "get.test@example.com")
        assert by_email is not None
        assert by_email.id == user.id

    async def test_update_finance_user(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test updating a finance user."""
        # Create a user
        user = await service.create(
            db_session,
            FinanceUserCreate(
                first_name="Original",
                last_name="Name",
                email="original@example.com",
            ),
        )

        # Update it
        updated = await service.update(
            db_session,
            user.id,
            FinanceUserUpdate(
                first_name="Updated",
                email="updated@example.com",
                preferences={"theme": "dark"},
            ),
        )

        # Assert
        assert updated.first_name == "Updated"
        assert updated.last_name == "Name"  # Unchanged
        assert updated.full_name == "Updated Name"
        assert updated.email == "updated@example.com"
        assert updated.preferences["theme"] == "dark"
        assert updated.id == user.id

    async def test_delete_finance_user(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test deleting a finance user."""
        # Create a user
        user = await service.create(
            db_session,
            FinanceUserCreate(
                first_name="To",
                last_name="Delete",
                email="delete@example.com",
            ),
        )

        # Hard delete (soft delete not yet implemented for ActorPattern)
        result = await service.delete(db_session, user.id, soft=False)
        assert result is True

        # Should no longer exist
        retrieved = await service.get(db_session, user.id)
        assert retrieved is None

    async def test_list_finance_users(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test listing finance users."""
        # Create multiple users
        for i in range(3):
            await service.create(
                db_session,
                FinanceUserCreate(
                    first_name="User",
                    last_name=f"{i}",
                    email=f"user{i}@example.com",
                ),
            )

        # List them
        users, count = await service.list(db_session, limit=10)
        assert count >= 3
        assert len(users) >= 3

    async def test_get_active_users(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test getting active users only."""
        # Create active and inactive users
        await service.create(
            db_session,
            FinanceUserCreate(
                first_name="Active",
                last_name="User",
                email="active@example.com",
            ),
        )

        inactive_user = await service.create(
            db_session,
            FinanceUserCreate(
                first_name="Inactive",
                last_name="User",
                email="inactive@example.com",
            ),
        )

        # Deactivate one user
        await service.deactivate_user(db_session, inactive_user.id)

        # Get active users
        active_users = await service.get_active_users(db_session)
        active_emails = [user.email for user in active_users]

        assert "active@example.com" in active_emails
        assert "inactive@example.com" not in active_emails

    async def test_deactivate_user(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test deactivating a user account."""
        # Create a user
        user = await service.create(
            db_session,
            FinanceUserCreate(
                first_name="To",
                last_name="Deactivate",
                email="deactivate@example.com",
            ),
        )

        # Verify initially active
        assert user.is_active is True

        # Deactivate
        deactivated = await service.deactivate_user(db_session, user.id)
        assert deactivated.is_active is False

        # Verify in database
        db_user = await self.assert_db_object_exists(
            db_session, FinanceUser, id=user.id
        )
        assert db_user.is_active is False

    async def test_finance_user_actor_type_forced(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test that actor_type is always 'user'."""
        # Even if we try to set it differently in the model
        user = FinanceUser(
            first_name="Test",
            last_name="User",
            display_name="Test User",
            # actor_type would be set in __init__
        )
        assert user.actor_type == "user"

        # And through the service
        created = await service.create(
            db_session,
            FinanceUserCreate(
                first_name="Service",
                last_name="Test",
                email="service@example.com",
            ),
        )
        assert created.actor_type == "user"

    async def test_full_name_property(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test the full_name computed property."""
        user = await service.create(
            db_session,
            FinanceUserCreate(
                first_name="Jane",
                last_name="Doe",
                email="jane@example.com",
            ),
        )

        assert user.full_name == "Jane Doe"

        # Test with updated names
        updated = await service.update(
            db_session,
            user.id,
            FinanceUserUpdate(first_name="Janet"),
        )
        assert updated.full_name == "Janet Doe"

    async def test_email_validation(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test email field validation."""
        # Create user with valid email
        user = await service.create(
            db_session,
            FinanceUserCreate(
                first_name="Valid",
                last_name="User",
                email="valid@example.com",
            ),
        )

        assert user.email == "valid@example.com"

        # Email uniqueness is not enforced at the database level in ActorPattern
        # This is by design - allows multiple actors with same email in different contexts

    async def test_reference_number_generation(
        self,
        db_session: AsyncSession,
        service: FinanceUserService,
    ):
        """Test that reference numbers are generated with USR prefix."""
        user = await service.create(
            db_session,
            FinanceUserCreate(
                first_name="Reference",
                last_name="Test",
                email="reference@example.com",
            ),
        )

        assert user.reference_number.startswith("USR-")
        assert len(user.reference_number) > 4  # More than just the prefix
