"""Output schemas for UserAccount links (MVP)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from datetime import datetime
    from uuid import UUID


class UserAccountResponse(BaseModel):
    id: UUID
    reference_number: str

    user_id: UUID
    account_id: UUID
    can_view: bool
    can_write: bool

    created_at: datetime
    updated_at: datetime | None

    class Config:
        from_attributes = True
