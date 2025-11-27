"""Input schemas for User operations."""

from typing import Any, ClassVar

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """Schema for creating a user.

    Note: password_hash is not included here - it should be set
    by the calling code after hashing the raw password via
    pattern_stack.atoms.security.get_password_hash().
    """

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
    password_hash: str | None = Field(
        None,
        description="Pre-hashed password (set by service layer)",
    )

    class Config:
        """Pydantic configuration."""

        json_schema_extra: ClassVar = {
            "example": {
                "first_name": "John",
                "last_name": "Doe",
                "email": "john.doe@example.com",
                "phone": "+1-555-0123",
            }
        }


class UserUpdate(BaseModel):
    """Schema for updating a user."""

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
    password_hash: str | None = Field(
        None,
        description="Pre-hashed password (set by service layer for password changes)",
    )
    oauth_accounts: dict[str, Any] | None = Field(
        None, description="OAuth account links"
    )
