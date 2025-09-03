"""Common schema components used across multiple patterns."""

from typing import Any, Literal

from pydantic import Field, field_validator

from pattern_stack.atoms.patterns.schemas.base import TypedJSONSchema


class Address(TypedJSONSchema):
    """Physical or mailing address schema."""

    street1: str | None = Field(None, max_length=100)
    street2: str | None = Field(None, max_length=100)
    city: str | None = Field(None, max_length=50)
    state: str | None = Field(None, max_length=50)
    postal_code: str | None = Field(None, max_length=20)
    country: str = Field(default="US", min_length=2, max_length=2)

    @field_validator("country")
    @classmethod
    def validate_country(cls, v: str) -> str:
        """Ensure country code is uppercase."""
        return v.upper()

    @field_validator("postal_code")
    @classmethod
    def validate_postal_code(cls, v: str | None) -> str | None:
        """Clean up postal code formatting."""
        if v:
            # Remove common formatting characters
            return v.replace(" ", "").replace("-", "").upper()
        return v


class NotificationPreferences(TypedJSONSchema):
    """User notification preferences schema."""

    email_enabled: bool = True
    sms_enabled: bool = False
    push_enabled: bool = True

    # Notification types
    marketing: bool = False
    updates: bool = True
    security: bool = True

    # Frequency settings
    digest_frequency: Literal["immediate", "daily", "weekly", "monthly"] = "immediate"
    quiet_hours_start: int | None = Field(None, ge=0, le=23)
    quiet_hours_end: int | None = Field(None, ge=0, le=23)

    @field_validator("quiet_hours_end")
    @classmethod
    def validate_quiet_hours(cls, v: int | None, info: Any) -> int | None:
        """Ensure quiet hours end is after start."""
        if v is not None and info.data.get("quiet_hours_start") is not None:
            start = info.data["quiet_hours_start"]
            if v == start:
                raise ValueError("Quiet hours end must be different from start")
        return v
