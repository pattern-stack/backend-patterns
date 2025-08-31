"""Output schemas for Household responses."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class HouseholdResponse(BaseModel):
    """Full household response."""

    id: UUID
    reference_number: str
    display_name: str
    actor_type: str  # Always "organization"
    email: str | None
    phone: str | None
    profile_data: dict[str, Any]
    activity_count: int
    last_activity_at: datetime | None
    created_at: datetime
    updated_at: datetime | None

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class HouseholdPublicResponse(BaseModel):
    """Public household response with limited fields."""

    id: UUID
    reference_number: str
    display_name: str

    class Config:
        """Pydantic configuration."""

        from_attributes = True
