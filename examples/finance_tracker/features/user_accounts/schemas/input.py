"""Input schemas for UserAccount links (MVP)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from uuid import UUID


class UserAccountCreate(BaseModel):
    user_id: UUID = Field(..., description="FinanceUser ID")
    account_id: UUID = Field(..., description="Account ID")
    can_view: bool = Field(default=True)
    can_write: bool = Field(default=False)


class UserAccountUpdate(BaseModel):
    can_view: bool | None = Field(default=None)
    can_write: bool | None = Field(default=None)
