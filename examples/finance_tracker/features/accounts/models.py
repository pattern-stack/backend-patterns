"""Account model for finance tracker.

Implements the Account entity using ActorPattern to represent financial accounts
(checking, savings, credit cards) with simple status management.
"""

from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import Boolean, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns import ActorPattern


class Account(ActorPattern):
    """Account entity representing financial accounts.

    Uses ActorPattern configured as an "account" type actor for consistency
    with the finance tracker architecture. Account status is managed through
    a simple status field rather than complex state machines.
    """

    __tablename__ = "accounts"

    class Pattern:
        """Pattern configuration for Account."""

        entity = "account"
        reference_prefix = "ACCT"  # Generates: ACCT-2024-ABC123

        # Change tracking for financial audit requirements
        track_changes = True
        change_retention = "2555d"  # 7 years for financial records

    # Foreign key to household
    household_id: Mapped[UUID] = mapped_column(
        ForeignKey("households.id"),
        nullable=False,
        index=True,
        comment="Household that owns this account",
    )

    # Account type and identification
    account_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        comment="Type of account: CHECKING, SAVINGS, CREDIT_CARD, LOAN, INVESTMENT",
    )

    # Account status (simple field instead of state machine)
    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
        index=True,
        comment="Account status: active, frozen, closed",
    )

    # Financial fields
    current_balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        nullable=False,
        comment="Current account balance",
    )

    available_balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        nullable=False,
        comment="Available balance (may differ from current for credit accounts)",
    )

    # Configuration for transaction processing
    source_debits_are_positive: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="If true, positive amounts from data source represent debits",
    )

    def __init__(self, **kwargs: Any) -> None:
        """Initialize account with account actor type.

        Args:
            **kwargs: Field values for the account
        """
        # Force actor_type to "account" for all accounts
        kwargs["actor_type"] = "account"

        # No need to set display_name from name since we use display_name directly

        # Set available_balance to current_balance if not provided
        if "available_balance" not in kwargs and "current_balance" in kwargs:
            kwargs["available_balance"] = kwargs["current_balance"]

        super().__init__(**kwargs)

    @property
    def is_active(self) -> bool:
        """Check if account is active."""
        return self.status == "active"

    @property
    def is_frozen(self) -> bool:
        """Check if account is frozen."""
        return self.status == "frozen"

    @property
    def is_closed(self) -> bool:
        """Check if account is closed."""
        return self.status == "closed"

    def can_transact(self) -> bool:
        """Check if account can process transactions."""
        return self.status == "active"
