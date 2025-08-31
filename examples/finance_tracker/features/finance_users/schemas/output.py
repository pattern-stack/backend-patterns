"""Output schemas for FinanceUser responses."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class FinanceUserResponse(BaseModel):
    """Full finance user response."""

    id: UUID
    reference_number: str
    first_name: str
    last_name: str
    full_name: str
    display_name: str
    email: str
    phone: str | None
    actor_type: str  # Always "user"
    is_active: bool
    preferences: dict[str, Any]
    activity_count: int
    last_activity_at: datetime | None
    created_at: datetime
    updated_at: datetime | None

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class FinanceUserPublicResponse(BaseModel):
    """Public finance user response with limited fields."""

    id: UUID
    reference_number: str
    first_name: str
    last_name: str
    full_name: str
    display_name: str

    class Config:
        """Pydantic configuration."""

        from_attributes = True
