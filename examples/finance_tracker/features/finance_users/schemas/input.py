"""Input schemas for FinanceUser operations."""

from typing import Any, ClassVar

from pydantic import BaseModel, EmailStr, Field


class FinanceUserCreate(BaseModel):
    """Schema for creating a finance user."""

    first_name: str = Field(
        ..., min_length=1, max_length=100, description="User's first name"
    )
    last_name: str = Field(
        ..., min_length=1, max_length=100, description="User's last name"
    )
    email: EmailStr = Field(..., description="User's email address")
    phone: str | None = Field(None, max_length=20, description="Contact phone for user")
    display_name: str | None = Field(
        None,
        min_length=1,
        max_length=255,
        description="Custom display name (defaults to full name if not provided)",
    )
    preferences: dict[str, Any] = Field(
        default_factory=dict,
        description="User preferences and settings (theme, currency, timezone, etc.)",
    )

    class Config:
        """Pydantic configuration."""

        json_schema_extra: ClassVar = {
            "example": {
                "first_name": "John",
                "last_name": "Doe",
                "email": "john.doe@example.com",
                "phone": "+1-555-0123",
                "preferences": {
                    "theme": "dark",
                    "currency": "USD",
                    "timezone": "EST",
                    "notifications": {"email": True, "push": False},
                },
            }
        }


class FinanceUserUpdate(BaseModel):
    """Schema for updating a finance user."""

    first_name: str | None = Field(
        None, min_length=1, max_length=100, description="User's first name"
    )
    last_name: str | None = Field(
        None, min_length=1, max_length=100, description="User's last name"
    )
    email: EmailStr | None = Field(None, description="User's email address")
    phone: str | None = Field(None, max_length=20, description="Contact phone for user")
    display_name: str | None = Field(
        None, min_length=1, max_length=255, description="Custom display name"
    )
    is_active: bool | None = Field(
        None, description="Whether the user account is active"
    )
    preferences: dict[str, Any] | None = Field(
        None, description="User preferences and settings"
    )
