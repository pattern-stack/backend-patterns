"""Input schemas for UserHousehold memberships."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from uuid import UUID

Role = Literal["OWNER", "ADMIN", "MEMBER", "VIEWER"]
Status = Literal["invited", "active", "suspended", "removed"]


class UserHouseholdCreate(BaseModel):
    """Create a new membership invitation."""

    user_id: UUID = Field(..., description="FinanceUser ID")
    household_id: UUID = Field(..., description="Household ID")
    role: Role = Field(default="MEMBER")
    invited_by: UUID | None = Field(default=None)


class UserHouseholdUpdate(BaseModel):
    """Update membership role or request state transition via status."""

    role: Role | None = Field(default=None)
    status: Status | None = Field(default=None)
