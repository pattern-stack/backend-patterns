"""Tests for Household feature."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from examples.finance_tracker.features.households import (
    Household,
    HouseholdCreate,
    HouseholdService,
    HouseholdUpdate,
)
from pattern_stack.testing.base import BaseServiceTest


class TestHouseholdService(BaseServiceTest):
    """Test suite for HouseholdService."""

    @pytest.fixture
    def service(self) -> HouseholdService:
        """Provide HouseholdService instance."""
        return HouseholdService()

    async def test_create_household(
        self,
        db_session: AsyncSession,
        service: HouseholdService,
    ):
        """Test creating a household."""
        # Arrange
        create_data = HouseholdCreate(
            display_name="Test Family",
            email="family@example.com",
            phone="+1-555-0100",
            profile_data={"currency": "USD", "timezone": "EST"},
        )

        # Act
        household = await service.create(db_session, create_data)

        # Assert
        assert household.id is not None
        assert household.display_name == "Test Family"
        assert household.actor_type == "organization"  # Auto-set
        assert household.email == "family@example.com"
        assert household.reference_number.startswith("HH-")
        assert household.profile_data["currency"] == "USD"

        # Verify in database
        db_household = await self.assert_db_object_exists(
            db_session, Household, id=household.id
        )
        assert db_household.display_name == "Test Family"

    async def test_get_household(
        self,
        db_session: AsyncSession,
        service: HouseholdService,
    ):
        """Test retrieving a household."""
        # Create a household first
        household = await service.create(
            db_session,
            HouseholdCreate(display_name="Get Test Family"),
        )

        # Test get by ID
        retrieved = await service.get(db_session, household.id)
        assert retrieved is not None
        assert retrieved.id == household.id
        assert retrieved.display_name == "Get Test Family"

        # Test get by reference
        by_ref = await service.get_by_reference(db_session, household.reference_number)
        assert by_ref is not None
        assert by_ref.id == household.id

    async def test_update_household(
        self,
        db_session: AsyncSession,
        service: HouseholdService,
    ):
        """Test updating a household."""
        # Create a household
        household = await service.create(
            db_session,
            HouseholdCreate(display_name="Original Name"),
        )

        # Update it
        updated = await service.update(
            db_session,
            household.id,
            HouseholdUpdate(
                display_name="Updated Name",
                email="updated@example.com",
            ),
        )

        # Assert
        assert updated.display_name == "Updated Name"
        assert updated.email == "updated@example.com"
        assert updated.id == household.id

    async def test_delete_household(
        self,
        db_session: AsyncSession,
        service: HouseholdService,
    ):
        """Test deleting a household."""
        # Create a household
        household = await service.create(
            db_session,
            HouseholdCreate(display_name="To Delete"),
        )

        # Soft delete
        result = await service.delete(db_session, household.id, soft=True)
        assert result is True

        # Should still exist but marked as deleted
        retrieved = await service.get(db_session, household.id)
        assert retrieved is not None
        assert retrieved.profile_data.get("deleted") is True

    async def test_list_households(
        self,
        db_session: AsyncSession,
        service: HouseholdService,
    ):
        """Test listing households."""
        # Create multiple households
        for i in range(3):
            await service.create(
                db_session,
                HouseholdCreate(display_name=f"Family {i}"),
            )

        # List them
        households, count = await service.list(db_session, limit=10)
        assert count >= 3
        assert len(households) >= 3

    async def test_household_actor_type_forced(
        self,
        db_session: AsyncSession,
        service: HouseholdService,
    ):
        """Test that actor_type is always 'organization'."""
        # Even if we try to set it differently in the model
        household = Household(
            display_name="Test",
            # actor_type would be set in __init__
        )
        assert household.actor_type == "organization"

        # And through the service
        created = await service.create(
            db_session,
            HouseholdCreate(display_name="Service Test"),
        )
        assert created.actor_type == "organization"
