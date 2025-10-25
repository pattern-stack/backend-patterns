"""Service for transaction operations.

Provides basic import/enrichment workflow for transactions.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import and_, select

from examples.finance_tracker.features.transactions.models import Transaction
from examples.finance_tracker.features.transactions.schemas import (
    TransactionCreate,
    TransactionUpdate,
)
from pattern_stack.atoms.patterns.services import BaseService

if TYPE_CHECKING:
    from datetime import date
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession


class TransactionService(
    BaseService[Transaction, TransactionCreate, TransactionUpdate]
):
    """Service for transaction operations."""

    model = Transaction

    async def import_transaction(
        self, db: AsyncSession, data: TransactionCreate
    ) -> Transaction:
        """Import a new transaction in pending state."""
        # BaseService.create handles reference number + commit
        return await self.create(db, data)

    async def assign_subcategory(
        self, db: AsyncSession, transaction_id: UUID, subcategory_id: UUID
    ) -> Transaction:
        """Assign subcategory to a transaction."""
        txn = await self.get(db, transaction_id)
        if not txn:
            raise ValueError("Transaction not found")
        txn.subcategory_id = subcategory_id
        await db.commit()
        await db.refresh(txn)
        return txn

    async def assign_users(
        self, db: AsyncSession, transaction_id: UUID, user_ids: list[UUID]
    ) -> Transaction:
        """Assign users to a transaction."""
        txn = await self.get(db, transaction_id)
        if not txn:
            raise ValueError("Transaction not found")
        # Store as strings to ensure JSON serializable without custom encoders
        txn.assigned_users = [str(u) for u in user_ids]
        await db.commit()
        await db.refresh(txn)
        return txn

    async def activate(self, db: AsyncSession, transaction_id: UUID) -> Transaction:
        """Activate a transaction once enriched and ready.

        Requires subcategory to be assigned.
        """
        txn = await self.get(db, transaction_id)
        if not txn:
            raise ValueError("Transaction not found")

        if txn.subcategory_id is None:
            raise ValueError("Cannot activate: subcategory not assigned")

        if txn.is_active:
            return txn

        # Perform state transition and persist
        txn.transition_to("active")
        await db.commit()
        await db.refresh(txn)
        return txn

    async def get_pending(
        self, db: AsyncSession, account_id: UUID | None = None
    ) -> list[Transaction]:
        """Get pending transactions, optionally filtered by account."""
        query = select(Transaction).where(Transaction.state == "pending")
        if account_id is not None:
            query = query.where(Transaction.account_id == account_id)
        query = query.order_by(Transaction.transaction_date.desc())
        result = await db.execute(query)
        return list(result.scalars().all())

    async def get_by_account(
        self,
        db: AsyncSession,
        account_id: UUID,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[Transaction]:
        """Get account transactions by date range."""
        conditions = [Transaction.account_id == account_id]
        if start_date is not None:
            conditions.append(Transaction.transaction_date >= start_date)
        if end_date is not None:
            conditions.append(Transaction.transaction_date <= end_date)

        query = (
            select(Transaction)
            .where(and_(*conditions))
            .order_by(Transaction.transaction_date.desc())
        )
        result = await db.execute(query)
        return list(result.scalars().all())
