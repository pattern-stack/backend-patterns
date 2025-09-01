"""Account service for finance tracker.

Provides account management operations including creation, updates,
and status management (freeze/unfreeze/close operations).
"""

from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from examples.finance_tracker.features.accounts.models import Account
from examples.finance_tracker.features.accounts.schemas.input import (
    AccountCreate,
    AccountUpdate,
)
from pattern_stack.atoms.patterns.services.base import BaseService


class AccountService(BaseService[Account, AccountCreate, AccountUpdate]):
    """Service for account operations."""

    model = Account

    async def create(
        self,
        db: AsyncSession,
        data: AccountCreate,
    ) -> Account:
        """Create account, handling initial_balance conversion."""
        # Convert schema to dict and handle special fields
        obj_data = data.model_dump(exclude_unset=True)

        # Convert initial_balance to current_balance and available_balance
        if "initial_balance" in obj_data:
            initial_balance = obj_data.pop("initial_balance")
            obj_data["current_balance"] = initial_balance
            obj_data["available_balance"] = initial_balance

        # Handle description field by putting it in profile_data
        description = obj_data.pop("description", None)
        if description:
            profile_data = obj_data.get("profile_data", {})
            profile_data["description"] = description
            obj_data["profile_data"] = profile_data

        # Use parent class create logic with our modified data
        obj = self.model(**obj_data)
        db.add(obj)

        try:
            await db.commit()
            await db.refresh(obj)
        except Exception as e:
            await db.rollback()
            # Handle common constraint violations like in BaseService
            error_msg = str(e).lower()
            if "reference_number" in error_msg:
                raise ValueError(
                    "Failed to generate unique reference number. Please retry."
                ) from e
            if "unique" in error_msg or "duplicate" in error_msg:
                raise ValueError(
                    f"A {self.model.__name__} with these values already exists."
                ) from e
            raise

        return obj

    async def create_with_initial_balance(
        self,
        db: AsyncSession,
        data: AccountCreate,
        initial_balance: Decimal,
    ) -> Account:
        """Create account with an initial balance.

        This method is deprecated - use create() with initial_balance in data instead.
        """
        # Update the data with the initial balance
        data_dict = data.model_dump()
        data_dict["initial_balance"] = initial_balance
        updated_data = AccountCreate(**data_dict)

        return await self.create(db, updated_data)

    async def freeze_account(
        self, db: AsyncSession, account_id: UUID, reason: str | None = None
    ) -> Account:
        """Freeze an account to prevent transactions.

        Args:
            db: Database session
            account_id: Account UUID
            reason: Optional reason for freezing

        Returns:
            Updated account

        Raises:
            ValueError: If account not found or already frozen/closed
        """
        account = await self.get(db, account_id)
        if not account:
            raise ValueError("Account not found")

        if account.status in ("frozen", "closed"):
            raise ValueError(f"Cannot freeze account that is already {account.status}")

        # Freeze the account and set available balance to zero
        account.status = "frozen"
        account.available_balance = Decimal("0.00")

        # Store freeze reason in profile_data if provided
        if reason:
            if account.profile_data is None:
                account.profile_data = {}
            account.profile_data["freeze_reason"] = reason
            # Mark the field as modified for SQLAlchemy
            from sqlalchemy.orm import attributes

            attributes.flag_modified(account, "profile_data")

        await db.commit()
        await db.refresh(account)
        return account

    async def unfreeze_account(self, db: AsyncSession, account_id: UUID) -> Account:
        """Unfreeze an account to allow transactions.

        Args:
            db: Database session
            account_id: Account UUID

        Returns:
            Updated account

        Raises:
            ValueError: If account not found or not frozen
        """
        account = await self.get(db, account_id)
        if not account:
            raise ValueError("Account not found")

        if account.status != "frozen":
            raise ValueError(f"Cannot unfreeze account that is {account.status}")

        # Unfreeze and restore available balance
        account.status = "active"
        account.available_balance = account.current_balance

        # Clear freeze reason from profile_data
        if account.profile_data and "freeze_reason" in account.profile_data:
            del account.profile_data["freeze_reason"]
            # Mark the field as modified for SQLAlchemy
            from sqlalchemy.orm import attributes

            attributes.flag_modified(account, "profile_data")

        await db.commit()
        await db.refresh(account)
        return account

    async def close_account(self, db: AsyncSession, account_id: UUID) -> Account:
        """Close an account permanently.

        Args:
            db: Database session
            account_id: Account UUID

        Returns:
            Closed account

        Raises:
            ValueError: If account not found, already closed, or has non-zero balance
        """
        account = await self.get(db, account_id)
        if not account:
            raise ValueError("Account not found")

        if account.status == "closed":
            raise ValueError("Account is already closed")

        if account.current_balance != Decimal("0.00"):
            raise ValueError("Cannot close account with non-zero balance")

        # Close the account
        account.status = "closed"
        account.available_balance = Decimal("0.00")

        await db.commit()
        await db.refresh(account)
        return account

    async def update_balance(
        self,
        db: AsyncSession,
        account_id: UUID,
        amount: Decimal,
        is_debit: bool,
        update_available: bool = True,
    ) -> Account:
        """Update account balance from a transaction.

        Args:
            db: Database session
            account_id: Account UUID
            amount: Transaction amount
            is_debit: Whether this is a debit (subtract) or credit (add)
            update_available: Whether to also update available_balance

        Returns:
            Updated account

        Raises:
            ValueError: If account not found or cannot transact
        """
        account = await self.get(db, account_id)
        if not account:
            raise ValueError("Account not found")

        if not account.can_transact():
            raise ValueError(f"Cannot update balance on {account.status} account")

        # Update current balance
        if is_debit:
            account.current_balance -= amount
        else:
            account.current_balance += amount

        # Update available balance if requested
        if update_available:
            account.available_balance = account.current_balance

        await db.commit()
        await db.refresh(account)
        return account

    async def get_by_household(
        self,
        db: AsyncSession,
        household_id: UUID,
        include_closed: bool = False,
    ) -> list[Account]:
        """Get all accounts for a household.

        Args:
            db: Database session
            household_id: Household UUID
            include_closed: Whether to include closed accounts

        Returns:
            List of accounts
        """
        filters = {"household_id": household_id}
        accounts, _ = await self.list(db, filters=filters, limit=1000)

        if not include_closed:
            accounts = [acc for acc in accounts if acc.status != "closed"]

        return accounts

    async def get_by_type(
        self,
        db: AsyncSession,
        household_id: UUID,
        account_type: str,
    ) -> list[Account]:
        """Get accounts by type for a household.

        Args:
            db: Database session
            household_id: Household UUID
            account_type: Account type to filter by

        Returns:
            List of matching accounts
        """
        filters = {"household_id": household_id, "account_type": account_type}
        accounts, _ = await self.list(db, filters=filters, limit=1000)
        return accounts
