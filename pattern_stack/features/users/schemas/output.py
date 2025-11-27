"""Output schemas for User responses."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, computed_field


class UserResponse(BaseModel):
    """Full user response (for authenticated user viewing their own data)."""

    id: UUID
    reference_number: str
    first_name: str
    last_name: str
    display_name: str
    email: str
    phone: str | None
    actor_type: str  # Always "user"
    is_active: bool
    oauth_accounts: dict[str, Any]
    activity_count: int
    last_activity_at: datetime | None
    created_at: datetime
    updated_at: datetime | None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def full_name(self) -> str:
        """Get user's full name."""
        return f"{self.first_name} {self.last_name}"

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class UserPublicResponse(BaseModel):
    """Public user response with limited fields (for other users)."""

    id: UUID
    reference_number: str
    first_name: str
    last_name: str
    display_name: str

    @computed_field  # type: ignore[prop-decorator]
    @property
    def full_name(self) -> str:
        """Get user's full name."""
        return f"{self.first_name} {self.last_name}"

    class Config:
        """Pydantic configuration."""

        from_attributes = True
