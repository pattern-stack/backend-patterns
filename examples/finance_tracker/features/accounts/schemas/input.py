"""Account input schemas for creation and updates."""

from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

# Account type enumeration
AccountType = Literal["CHECKING", "SAVINGS", "CREDIT_CARD", "LOAN", "INVESTMENT"]

# Account status enumeration
AccountStatus = Literal["active", "frozen", "closed"]


class AccountCreate(BaseModel):
    """Schema for creating a new account."""

    household_id: UUID = Field(
        ..., description="UUID of the household that owns this account"
    )

    display_name: str = Field(
        ..., min_length=1, max_length=200, description="Display name for the account"
    )

    account_type: AccountType = Field(
        ..., description="Type of account (CHECKING, SAVINGS, etc.)"
    )

    initial_balance: Decimal = Field(
        default=Decimal("0.00"), description="Starting balance for the account"
    )

    source_debits_are_positive: bool = Field(
        default=False,
        description="Whether positive amounts from data source represent debits",
    )

    description: str | None = Field(
        default=None, max_length=500, description="Optional account description"
    )

    @field_validator("initial_balance")
    @classmethod
    def validate_initial_balance(cls, v: Decimal) -> Decimal:
        """Validate initial balance is reasonable."""
        if v < Decimal("-999999.99") or v > Decimal("999999.99"):
            raise ValueError(
                "Initial balance must be between -999,999.99 and 999,999.99"
            )
        return v

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, v: str) -> str:
        """Validate account display_name is not just whitespace."""
        if not v.strip():
            raise ValueError("Account display_name cannot be empty or just whitespace")
        return v.strip()


class AccountUpdate(BaseModel):
    """Schema for updating an existing account."""

    display_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
        description="Updated display name for the account",
    )

    status: AccountStatus | None = Field(
        default=None, description="Updated account status"
    )

    source_debits_are_positive: bool | None = Field(
        default=None, description="Updated debit sign configuration"
    )

    description: str | None = Field(
        default=None, max_length=500, description="Updated account description"
    )

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, v: str | None) -> str | None:
        """Validate account display_name if provided."""
        if v is not None and not v.strip():
            raise ValueError("Account display_name cannot be empty or just whitespace")
        return v.strip() if v is not None else None
