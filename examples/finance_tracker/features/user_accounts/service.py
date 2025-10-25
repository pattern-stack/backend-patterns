"""Service for user-account links (MVP)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from examples.finance_tracker.features.user_accounts.models import UserAccount
from examples.finance_tracker.features.user_accounts.schemas import (
    UserAccountCreate,
    UserAccountUpdate,
)
from pattern_stack.atoms.patterns.services import BaseService

if TYPE_CHECKING:
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession


class UserAccountService(
    BaseService[UserAccount, UserAccountCreate, UserAccountUpdate]
):
    """Service for linking users to accounts with basic permissions."""

    model = UserAccount

    async def link_user_to_account(
        self,
        db: AsyncSession,
        user_id: UUID,
        account_id: UUID,
        can_view: bool = True,
        can_write: bool = False,
    ) -> UserAccount:
        data = UserAccountCreate(
            user_id=user_id,
            account_id=account_id,
            can_view=can_view,
            can_write=can_write,
        )
        return await self.create(db, data)

    async def update_permissions(
        self,
        db: AsyncSession,
        link_id: UUID,
        can_view: bool | None = None,
        can_write: bool | None = None,
    ) -> UserAccount:
        link = await self.get(db, link_id)
        if not link:
            raise ValueError("UserAccount link not found")
        if can_view is not None:
            link.can_view = can_view
        if can_write is not None:
            link.can_write = can_write
        await db.commit()
        await db.refresh(link)
        return link

    async def get_account_owners(
        self, db: AsyncSession, account_id: UUID
    ) -> list[UserAccount]:
        query = select(UserAccount).where(UserAccount.entity_b_id == account_id)
        result = await db.execute(query)
        return list(result.scalars().all())

    async def get_user_accounts(
        self, db: AsyncSession, user_id: UUID
    ) -> list[UserAccount]:
        query = select(UserAccount).where(UserAccount.entity_a_id == user_id)
        result = await db.execute(query)
        return list(result.scalars().all())
