"""Service for household operations.

Handles all household-related data operations including CRUD and business logic.
"""

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from examples.finance_tracker.features.households.models import Household
from examples.finance_tracker.features.households.schemas import (
    HouseholdCreate,
    HouseholdUpdate,
)


class HouseholdService:
    """Service for household operations.

    Handles all data operations for Household entities. This service manages
    business logic but not authentication or authorization.
    """

    # ============================================================
    # Core CRUD Operations
    # ============================================================

    async def create(
        self,
        db: AsyncSession,
        data: HouseholdCreate,
    ) -> Household:
        """Create a new household.

        Args:
            db: Database session
            data: Creation data

        Returns:
            Created household instance

        Raises:
            ValueError: If validation fails
        """
        # Create household instance
        household = Household(
            display_name=data.display_name,
            email=data.email,
            phone=data.phone,
            profile_data=data.profile_data,
        )

        db.add(household)

        try:
            await db.commit()
            await db.refresh(household)
        except IntegrityError as e:
            await db.rollback()
            # Most likely duplicate reference number (extremely rare)
            if "reference_number" in str(e).lower():
                raise ValueError(
                    "Failed to generate unique reference number. Please retry."
                ) from e
            raise

        return household

    async def get(
        self,
        db: AsyncSession,
        household_id: uuid.UUID,
    ) -> Household | None:
        """Get household by ID.

        Args:
            db: Database session
            household_id: Household UUID

        Returns:
            Household if found, None otherwise
        """
        return await db.get(Household, household_id)

    async def get_by_reference(
        self,
        db: AsyncSession,
        reference_number: str,
    ) -> Household | None:
        """Get household by reference number.

        Args:
            db: Database session
            reference_number: Reference number (e.g., HH-2024-ABC123)

        Returns:
            Household if found, None otherwise
        """
        result = await db.execute(
            select(Household).where(Household.reference_number == reference_number)
        )
        return result.scalar_one_or_none()

    async def update(
        self,
        db: AsyncSession,
        household_id: uuid.UUID,
        data: HouseholdUpdate,
    ) -> Household:
        """Update household.

        Args:
            db: Database session
            household_id: Household UUID
            data: Fields to update

        Returns:
            Updated household

        Raises:
            ValueError: If household not found
        """
        household = await self.get(db, household_id)
        if not household:
            raise ValueError("Household not found")

        # Update fields
        update_dict = data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(household, field, value)

        household.updated_at = func.now()

        try:
            await db.commit()
            await db.refresh(household)
        except IntegrityError as e:
            await db.rollback()
            raise ValueError(f"Update failed: {e!s}") from e

        return household

    async def delete(
        self,
        db: AsyncSession,
        household_id: uuid.UUID,
        soft: bool = True,
    ) -> bool:
        """Delete household.

        Args:
            db: Database session
            household_id: Household UUID
            soft: If True, soft delete; if False, hard delete

        Returns:
            True if deleted, False if not found
        """
        household = await self.get(db, household_id)
        if not household:
            return False

        if soft:
            # TODO: Implement soft delete when available in pattern
            # For now, we'll add a deleted flag to profile_data
            household.profile_data["deleted"] = True
            household.profile_data["deleted_at"] = func.now()
        else:
            await db.delete(household)

        await db.commit()
        return True

    async def list(
        self,
        db: AsyncSession,
        offset: int = 0,
        limit: int = 100,
        **filters: Any,
    ) -> tuple[list[Household], int]:
        """List households with pagination.

        Args:
            db: Database session
            offset: Number of records to skip
            limit: Maximum records to return
            **filters: Additional filter criteria

        Returns:
            Tuple of (households list, total count)
        """
        # Build query
        query = select(Household)
        count_query = select(func.count(Household.id))

        # Apply filters if any
        # Example: exclude soft-deleted households
        if not filters.get("include_deleted", False):
            query = query.where(~Household.profile_data.contains({"deleted": True}))
            count_query = count_query.where(
                ~Household.profile_data.contains({"deleted": True})
            )

        # Order by creation date (newest first)
        query = query.order_by(Household.created_at.desc())

        # Apply pagination
        query = query.offset(offset).limit(limit)

        # Execute queries
        households_result = await db.execute(query)
        households = households_result.scalars().all()

        total_result = await db.execute(count_query)
        total_count = total_result.scalar() or 0

        return list(households), total_count

    # ============================================================
    # Business Operations
    # ============================================================

    # Note: Activity tracking (record_activity) should be called at the
    # molecule layer when meaningful business events occur, not here in
    # the data service layer. The framework will eventually support
    # automatic activity tracking through:
    # 1. Event listeners on business events
    # 2. @tracks_activity decorator on molecule methods
    # 3. Pattern.activity_triggers configuration

    # Note: The profile_data JSON field from ActorPattern should be used
    # sparingly. For known fields, add proper columns. For dynamic profile
    # data, the framework will eventually support typed profiles through
    # Pydantic schemas (see BE-61).
