"""Service for household operations.

Handles all household-related data operations including CRUD and business logic.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from examples.finance_tracker.features.households.models import Household
from examples.finance_tracker.features.households.schemas import (
    HouseholdCreate,
    HouseholdUpdate,
)
from pattern_stack.atoms.patterns.services import BaseService


class HouseholdService(BaseService[Household, HouseholdCreate, HouseholdUpdate]):
    """Service for household operations.

    Extends BaseService with household-specific operations.
    Most CRUD operations are inherited from BaseService.
    """

    # Specify the model class for BaseService
    model = Household

    # ============================================================
    # Custom Methods (everything else is inherited from BaseService)
    # ============================================================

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

    # ============================================================
    # Notes from BE-50 Implementation
    # ============================================================

    # BaseService provides these methods automatically:
    # - create(db, data: HouseholdCreate) -> Household
    # - get(db, id: UUID) -> Household | None
    # - update(db, id: UUID, data: HouseholdUpdate) -> Household
    # - delete(db, id: UUID, soft: bool = True) -> bool
    # - list(db, offset: int = 0, limit: int = 100, **filters) -> tuple[list[Household], int]
    # - exists(db, **filters) -> bool
    # - count(db, **filters) -> int

    # Activity tracking (record_activity) should be called at the
    # molecule layer when meaningful business events occur, not here in
    # the data service layer. The framework will eventually support
    # automatic activity tracking through:
    # 1. Event listeners on business events
    # 2. @tracks_activity decorator on molecule methods
    # 3. Pattern.activity_triggers configuration

    # The profile_data JSON field from ActorPattern should be used
    # sparingly. For known fields, add proper columns. For dynamic profile
    # data, the framework will eventually support typed profiles through
    # Pydantic schemas (see BE-61).
