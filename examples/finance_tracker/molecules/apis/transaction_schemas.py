"""Permission-based schemas for Transaction API responses.

Demonstrates the API facade pattern with three permission levels:
- Public: Minimal transaction info for any authenticated user
- Owner: Additional account/categorization info for account owners
- Admin: Full audit trail and system fields
"""

from __future__ import annotations

from datetime import date, datetime  # noqa: TC003 - Pydantic requires at runtime
from decimal import Decimal  # noqa: TC003 - Pydantic requires at runtime
from uuid import UUID  # noqa: TC003 - Pydantic requires at runtime

from pydantic import BaseModel, ConfigDict


class TransactionPublic(BaseModel):
    """Public view of transaction - minimal info for any authenticated user.

    Fields visible to any authenticated user who can see this transaction.
    Includes only basic transaction details without sensitive account information.
    """

    model_config = ConfigDict(from_attributes=True)

    # Identity
    id: UUID
    reference_number: str

    # Transaction details
    amount: Decimal
    transaction_date: date
    description: str

    # State
    state: str
    is_pending: bool
    is_active: bool


class TransactionOwner(TransactionPublic):
    """Owner view - includes account and categorization info.

    Fields visible to users who own the account this transaction belongs to.
    Adds account relationship, categorization, and assignment details.
    """

    # Account context
    account_id: UUID
    subcategory_id: UUID | None

    # Assignment and categorization
    assigned_users: list[str]  # List of UUID strings
    needs_categorization: bool


class TransactionAdmin(TransactionOwner):
    """Admin view - includes full audit trail.

    Fields visible only to administrators.
    Adds complete audit information including timestamps.
    """

    # Audit fields
    created_at: datetime
    updated_at: datetime | None
