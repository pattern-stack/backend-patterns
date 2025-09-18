"""Output schemas for UserHousehold memberships."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from datetime import datetime
    from uuid import UUID


class UserHouseholdResponse(BaseModel):
    id: UUID
    reference_number: str

    # Mapped convenience fields
    user_id: UUID
    household_id: UUID
    role: str
    state: str

    invited_by: UUID | None
    invited_at: datetime

    created_at: datetime
    updated_at: datetime | None

    class Config:
        from_attributes = True
