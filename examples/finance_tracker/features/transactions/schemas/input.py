"""Input schemas for Transactions."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, Field, field_validator

if TYPE_CHECKING:
    from datetime import date
    from decimal import Decimal
    from uuid import UUID


class TransactionCreate(BaseModel):
    """Schema for importing a new transaction."""

    account_id: UUID = Field(..., description="Account UUID")
    amount: Decimal = Field(..., description="Transaction amount")
    description: str = Field(..., min_length=1, max_length=500)
    transaction_date: date = Field(..., description="Posting date")

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Description cannot be empty")
        return v.strip()


class TransactionUpdate(BaseModel):
    """Schema for enriching a transaction."""

    subcategory_id: UUID | None = Field(
        default=None, description="Assigned subcategory (child category only)"
    )
    assigned_users: list[UUID] | None = Field(
        default=None, description="List of assigned user UUIDs"
    )
