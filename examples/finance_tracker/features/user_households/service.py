"""Service for user-household memberships."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import and_, select

from examples.finance_tracker.features.user_households.models import UserHousehold
from examples.finance_tracker.features.user_households.schemas import (
    UserHouseholdCreate,
    UserHouseholdUpdate,
)
from pattern_stack.atoms.patterns.services import BaseService

if TYPE_CHECKING:
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession

ACTIVE_STATES = {"invited", "active", "suspended"}


class UserHouseholdService(
    BaseService[UserHousehold, UserHouseholdCreate, UserHouseholdUpdate]
):
    """Service handling membership lifecycle and queries."""

    model = UserHousehold

    async def invite_user_to_household(
        self,
        db: AsyncSession,
        user_id: UUID,
        household_id: UUID,
        role: str,
        invited_by: UUID | None = None,
    ) -> UserHousehold:
        data = UserHouseholdCreate(
            user_id=user_id,
            household_id=household_id,
            role=role,
            invited_by=invited_by,
        )
        return await self.create(db, data)

    async def accept_invitation(
        self, db: AsyncSession, membership_id: UUID
    ) -> UserHousehold:
        membership = await self.get(db, membership_id)
        if not membership:
            raise ValueError("Membership not found")
        if str(membership.state) == "active":
            return membership
        membership.transition_to("active")
        await db.commit()
        await db.refresh(membership)
        return membership

    async def suspend_member(
        self, db: AsyncSession, membership_id: UUID, reason: str | None = None
    ) -> UserHousehold:
        membership = await self.get(db, membership_id)
        if not membership:
            raise ValueError("Membership not found")
        membership.transition_to("suspended")
        if reason:
            meta = dict(membership.relationship_metadata or {})
            meta["suspend_reason"] = reason
            membership.relationship_metadata = meta
        await db.commit()
        await db.refresh(membership)
        return membership

    async def remove_member(
        self, db: AsyncSession, membership_id: UUID
    ) -> UserHousehold:
        membership = await self.get(db, membership_id)
        if not membership:
            raise ValueError("Membership not found")
        membership.transition_to("removed")
        membership.is_active = False
        await db.commit()
        await db.refresh(membership)
        return membership

    async def get_household_members(
        self, db: AsyncSession, household_id: UUID
    ) -> list[UserHousehold]:
        query = select(UserHousehold).where(
            and_(
                UserHousehold.entity_b_id == household_id,  # household
                UserHousehold.state.in_(list(ACTIVE_STATES)),
            )
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    async def get_user_households(
        self, db: AsyncSession, user_id: UUID
    ) -> list[UserHousehold]:
        query = select(UserHousehold).where(
            and_(
                UserHousehold.entity_a_id == user_id,  # user
                UserHousehold.state.in_(list(ACTIVE_STATES)),
            )
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    async def update(
        self, db: AsyncSession, id: UUID, data: UserHouseholdUpdate
    ) -> UserHousehold:
        """Override to support role updates and state transitions via 'status'."""
        membership = await self.get(db, id)
        if not membership:
            raise ValueError("Membership not found")

        changed = False

        if data.role is not None and data.role != membership.role:
            membership.role = data.role
            changed = True

        if data.status is not None:
            target = data.status
            if target != membership.state:
                # Use EventPattern transition for validation and hooks
                membership.transition_to(target)
                changed = True

        if changed:
            await db.commit()
            await db.refresh(membership)

        return membership
