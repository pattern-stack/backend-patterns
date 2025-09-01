"""Account output schemas for API responses."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from examples.finance_tracker.features.accounts.schemas.input import (
    AccountStatus,
    AccountType,
)


class AccountResponse(BaseModel):
    """Schema for account API responses."""

    # Core identifiers
    id: UUID = Field(..., description="Account UUID")
    reference_number: str = Field(
        ..., description="Generated reference number (e.g., ACCT-2024-ABC123)"
    )

    # Relationships
    household_id: UUID = Field(..., description="UUID of the owning household")

    # Basic account info
    display_name: str = Field(..., description="Account display name")
    account_type: AccountType = Field(..., description="Type of account")
    status: AccountStatus = Field(..., description="Current account status")

    # Financial data
    current_balance: Decimal = Field(..., description="Current account balance")
    available_balance: Decimal = Field(
        ..., description="Available balance for transactions"
    )

    # Configuration
    source_debits_are_positive: bool = Field(
        ..., description="Debit sign configuration"
    )

    # Metadata
    profile_data: dict[str, Any] | None = Field(
        default=None, description="Additional account metadata (from ActorPattern)"
    )
    description: str | None = Field(default=None, description="Account description")

    # Timestamps
    created_at: datetime = Field(..., description="Account creation timestamp")
    updated_at: datetime | None = Field(
        default=None, description="Last update timestamp"
    )

    # Computed properties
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

    @property
    def can_transact(self) -> bool:
        """Check if account can process transactions."""
        return self.status == "active"

    class Config:
        """Pydantic configuration."""

        from_attributes = True  # Enable ORM mode


class AccountSummary(BaseModel):
    """Lightweight account summary for lists and references."""

    id: UUID = Field(..., description="Account UUID")
    reference_number: str = Field(..., description="Account reference number")
    display_name: str = Field(..., description="Account display name")
    account_type: AccountType = Field(..., description="Account type")
    status: AccountStatus = Field(..., description="Account status")
    current_balance: Decimal = Field(..., description="Current balance")

    class Config:
        """Pydantic configuration."""

        from_attributes = True
