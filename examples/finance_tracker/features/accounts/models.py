"""Account model for finance tracker.

Implements the Account entity using ActorPattern to represent financial accounts
(checking, savings, credit cards) with simple status management.
"""

from decimal import Decimal
from typing import Any, ClassVar
from uuid import UUID

from pattern_stack.atoms.fields.mixins import ExtensibleFieldsMixin
from pattern_stack.atoms.patterns import ActorPattern
from pattern_stack.atoms.patterns.fields import Field


class Account(ActorPattern, ExtensibleFieldsMixin):
    """Account entity representing financial accounts.

    Uses ActorPattern configured as an "account" type actor for consistency
    with the finance tracker architecture. Account status is managed through
    a simple status field rather than complex state machines.

    Now supports custom fields via ExtensibleFieldsMixin:
    - org_fields: Organization-defined custom fields
    - user_fields: User's personal custom fields
    - external_fields: Fields synced from external integrations
    """

    __tablename__ = "accounts"

    class Pattern:
        """Pattern configuration for Account."""

        entity = "account"
        reference_prefix = "ACCT"  # Generates: ACCT-2024-ABC123

        # BE-59 implemented - use field defaults instead of __init__ override
        field_defaults: ClassVar[dict[str, Any]] = {"actor_type": "account"}

        # Change tracking for financial audit requirements
        track_changes = True
        change_retention = "2555d"  # 7 years for financial records

    # Foreign key to household
    household_id: UUID = Field(
        UUID,
        foreign_key="households.id",
        required=True,
        index=True,
        description="Household that owns this account",
    )

    # Account type and identification
    account_type: str = Field(
        str,
        max_length=20,
        required=True,
        index=True,
        description="Type of account: CHECKING, SAVINGS, CREDIT_CARD, LOAN, INVESTMENT",
    )

    # Account status (simple field instead of state machine)
    status: str = Field(
        str,
        max_length=20,
        default="active",
        required=True,
        index=True,
        description="Account status: active, frozen, closed",
    )

    # Financial fields
    current_balance: Decimal = Field(
        Decimal,
        default=Decimal("0.00"),
        required=True,
        description="Current account balance",
    )

    available_balance: Decimal = Field(
        Decimal,
        default=Decimal("0.00"),
        required=True,
        description="Available balance (may differ from current for credit accounts)",
    )

    # Configuration for transaction processing
    source_debits_are_positive: bool = Field(
        bool,
        default=False,
        required=True,
        description="If true, positive amounts from data source represent debits",
    )

    def __init__(self, **kwargs: Any) -> None:
        """Initialize account with default values.

        Args:
            **kwargs: Field values for the account
        """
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
