"""Service for finance user operations.

Handles all finance user-related data operations including CRUD and business logic.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from examples.finance_tracker.features.finance_users.models import FinanceUser
from examples.finance_tracker.features.finance_users.schemas import (
    FinanceUserCreate,
    FinanceUserUpdate,
)
from pattern_stack.atoms.patterns.services import BaseService


class FinanceUserService(
    BaseService[FinanceUser, FinanceUserCreate, FinanceUserUpdate]
):
    """Service for finance user operations.

    Extends BaseService with finance user-specific operations.
    Most CRUD operations are inherited from BaseService.
    """

    # Specify the model class for BaseService
    model = FinanceUser

    # ============================================================
    # Custom Methods (everything else is inherited from BaseService)
    # ============================================================

    async def get_by_email(
        self,
        db: AsyncSession,
        email: str,
    ) -> FinanceUser | None:
        """Get finance user by email address.

        Args:
            db: Database session
            email: Email address to search for

        Returns:
            FinanceUser if found, None otherwise
        """
        result = await db.execute(select(FinanceUser).where(FinanceUser.email == email))
        return result.scalar_one_or_none()

    async def get_active_users(
        self,
        db: AsyncSession,
    ) -> list[FinanceUser]:
        """Get all active finance users.

        Args:
            db: Database session

        Returns:
            List of active FinanceUser instances
        """
        result = await db.execute(
            select(FinanceUser).where(FinanceUser.is_active == True)  # noqa: E712
        )
        return list(result.scalars().all())

    async def deactivate_user(
        self,
        db: AsyncSession,
        user_id,
    ) -> FinanceUser:
        """Deactivate a user account.

        Args:
            db: Database session
            user_id: User ID to deactivate (UUID)

        Returns:
            Updated FinanceUser instance

        Raises:
            ValueError: If user not found
        """
        user = await self.get(db, user_id)
        if not user:
            raise ValueError("FinanceUser not found")

        user.is_active = False
        # Note: Activity tracking (record_activity) should be called at the
        # molecule layer when meaningful business events occur, not here in
        # the data service layer.

        await db.commit()
        await db.refresh(user)
        return user

    # ============================================================
    # Notes from BE-50 Implementation
    # ============================================================

    # BaseService provides these methods automatically:
    # - create(db, data: FinanceUserCreate) -> FinanceUser
    # - get(db, id: UUID) -> FinanceUser | None
    # - update(db, id: UUID, data: FinanceUserUpdate) -> FinanceUser
    # - delete(db, id: UUID, soft: bool = True) -> bool
    # - list(db, offset: int = 0, limit: int = 100, **filters) -> tuple[list[FinanceUser], int]
    # - exists(db, **filters) -> bool
    # - count(db, **filters) -> int

    # Activity tracking (record_activity) should be called at the
    # molecule layer when meaningful business events occur, not here in
    # the data service layer. The framework will eventually support
    # automatic activity tracking through:
    # 1. Event listeners on business events
    # 2. @tracks_activity decorator on molecule methods
    # 3. Pattern.activity_triggers configuration

    # The preferences JSON field should be used for user-specific settings.
    # For known fields, we add proper columns. For dynamic preferences,
    # the framework will eventually support typed preferences through
    # Pydantic schemas (see BE-61).
