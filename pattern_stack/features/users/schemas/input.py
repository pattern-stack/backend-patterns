"""Input schemas for user operations."""

import re
from typing import Any

import pytz
from pydantic import BaseModel, EmailStr, Field, field_validator

# Cache timezone set at module level for performance
VALID_TIMEZONES = set(pytz.all_timezones)


class UserCreate(BaseModel):
    """Schema for creating a new user."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    username: str | None = Field(None, min_length=3, max_length=50)
    display_name: str | None = Field(None, max_length=200)
    timezone: str = Field(default="UTC", max_length=50)
    locale: str = Field(default="en-US", max_length=10)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Validate password meets comprehensive security requirements.

        Uses the centralized password validation from atoms.security.hashing
        to ensure consistent password policies across the application.
        """
        from pattern_stack.atoms.security.hashing import validate_password_strength

        is_valid, errors = validate_password_strength(v)
        if not is_valid:
            raise ValueError("; ".join(errors))
        return v

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, v: str) -> str:
        """Validate timezone is valid.

        Uses cached timezone set for performance optimization.
        """
        if v not in VALID_TIMEZONES:
            raise ValueError(f"Invalid timezone: {v}")
        return v

    @field_validator("locale")
    @classmethod
    def validate_locale(cls, v: str) -> str:
        """Validate locale format."""
        if not re.match(r"^[a-z]{2}-[A-Z]{2}$", v):
            raise ValueError(
                f"Invalid locale format: {v}. Expected format: xx-XX (e.g., en-US)"
            )
        return v

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str | None) -> str | None:
        """Validate username format."""
        if v is not None and not re.match(r"^[a-zA-Z0-9_-]+$", v):
            raise ValueError(
                "Username can only contain letters, numbers, underscores, and hyphens"
            )
        return v


class UserUpdate(BaseModel):
    """Schema for updating user information."""

    email: EmailStr | None = None
    first_name: str | None = Field(None, min_length=1, max_length=100)
    last_name: str | None = Field(None, min_length=1, max_length=100)
    username: str | None = Field(None, min_length=3, max_length=50)
    display_name: str | None = Field(None, max_length=200)
    timezone: str | None = Field(None, max_length=50)
    locale: str | None = Field(None, max_length=10)
    is_active: bool | None = None

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, v: str | None) -> str | None:
        """Validate timezone if provided."""
        if v is not None and v not in pytz.all_timezones:
            raise ValueError(f"Invalid timezone: {v}")
        return v

    @field_validator("locale")
    @classmethod
    def validate_locale(cls, v: str | None) -> str | None:
        """Validate locale if provided."""
        if v is not None and not re.match(r"^[a-z]{2}-[A-Z]{2}$", v):
            raise ValueError(f"Invalid locale format: {v}")
        return v

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str | None) -> str | None:
        """Validate username format if provided."""
        if v is not None and not re.match(r"^[a-zA-Z0-9_-]+$", v):
            raise ValueError(
                "Username can only contain letters, numbers, underscores, and hyphens"
            )
        return v


class UserPasswordChange(BaseModel):
    """Schema for changing user password."""

    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str, info: Any) -> str:
        """Validate new password meets requirements and is different from current."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")

        # Check it's different from current password
        if "current_password" in info.data and v == info.data["current_password"]:
            raise ValueError("New password must be different from current password")

        # Basic password strength checks
        if not re.search(r"[A-Za-z]", v):
            raise ValueError("Password must contain at least one letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")

        return v
