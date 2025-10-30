"""Output schemas for Transactions."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from datetime import date, datetime
    from decimal import Decimal
    from uuid import UUID


class TransactionResponse(BaseModel):
    """Full transaction response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    reference_number: str
    state: str

    account_id: UUID
    subcategory_id: UUID | None
    amount: Decimal
    description: str
    transaction_date: date
    assigned_users: list[str]

    created_at: datetime
    updated_at: datetime | None

    # Computed convenience flags
    is_pending: bool
    is_active: bool
    needs_categorization: bool
