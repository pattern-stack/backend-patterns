"""Common schema components used across multiple patterns."""

from typing import Any, Literal

from pydantic import Field, field_validator

from pattern_stack.atoms.patterns.schemas.base import TypedJSONSchema


class Address(TypedJSONSchema):
    """Physical or mailing address schema."""

    street1: str | None = Field(
        None, max_length=100, description="Primary street address line"
    )
    street2: str | None = Field(
        None, max_length=100, description="Secondary address line (apt/suite)"
    )
    city: str | None = Field(None, max_length=50, description="City or locality")
    state: str | None = Field(None, max_length=50, description="State/region/province")
    postal_code: str | None = Field(
        None, max_length=20, description="Postal or ZIP code"
    )
    country: str = Field(
        default="US", min_length=2, max_length=2, description="ISO-3166 alpha-2 code"
    )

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

    email_enabled: bool = Field(
        default=True, description="Enable notifications via email"
    )
    sms_enabled: bool = Field(default=False, description="Enable notifications via SMS")
    push_enabled: bool = Field(
        default=True, description="Enable push/mobile notifications"
    )

    # Notification types
    marketing: bool = Field(default=False, description="Receive marketing messages")
    updates: bool = Field(default=True, description="Receive product updates")
    security: bool = Field(default=True, description="Receive security alerts")

    # Frequency settings
    digest_frequency: Literal["immediate", "daily", "weekly", "monthly"] = Field(
        default="immediate", description="Digest frequency for non-urgent messages"
    )
    quiet_hours_start: int | None = Field(
        None, ge=0, le=23, description="Hour (0-23) when quiet hours start"
    )
    quiet_hours_end: int | None = Field(
        None, ge=0, le=23, description="Hour (0-23) when quiet hours end"
    )

    @field_validator("quiet_hours_end")
    @classmethod
    def validate_quiet_hours(cls, v: int | None, info: Any) -> int | None:
        """Ensure quiet hours end is different from start when both set."""
        if v is not None and info.data.get("quiet_hours_start") is not None:
            start = info.data["quiet_hours_start"]
            if v == start:
                raise ValueError("Quiet hours end must be different from start")
        return v
