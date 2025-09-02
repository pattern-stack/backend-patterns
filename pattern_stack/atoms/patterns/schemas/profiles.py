"""Built-in profile schemas for common actor types.

These schemas provide structured, validated profile data for different
types of actors in the system. Patterns can reference these by name or
define their own custom schemas.
"""

from typing import Any, Literal

from pydantic import EmailStr, Field, HttpUrl, field_validator

from pattern_stack.atoms.patterns.schemas.base import TypedJSONSchema
from pattern_stack.atoms.patterns.schemas.common import Address


class BasicProfile(TypedJSONSchema):
    """Minimal key-value profile for simple use cases."""

    notes: str | None = Field(None, max_length=2000)
    tags: list[str] = Field(default_factory=list)
    custom_fields: dict[str, Any] = Field(default_factory=dict)


class OrganizationProfile(TypedJSONSchema):
    """Organization-specific profile data."""

    # Company information
    industry: str | None = Field(None, max_length=100)
    size: Literal["small", "medium", "large", "enterprise"] | None = None
    website: HttpUrl | None = None
    description: str | None = Field(None, max_length=500)

    # Business settings
    timezone: str = Field(default="UTC")
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    fiscal_year_start: int | None = Field(None, ge=1, le=12)

    # Contact information
    main_phone: str | None = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$", max_length=20)
    support_email: EmailStr | None = None
    billing_email: EmailStr | None = None

    # Address
    headquarters: Address | None = None

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        """Ensure currency code is uppercase."""
        return v.upper()


class UserProfile(TypedJSONSchema):
    """User-specific profile data."""

    # Personal information
    first_name: str | None = Field(None, max_length=50)
    last_name: str | None = Field(None, max_length=50)
    middle_name: str | None = Field(None, max_length=50)
    title: str | None = Field(None, max_length=100)
    bio: str | None = Field(None, max_length=500)

    # Preferences
    timezone: str = Field(default="UTC")
    locale: str = Field(default="en-US", pattern="^[a-z]{2}-[A-Z]{2}$")
    theme: Literal["light", "dark", "auto"] = "auto"
    notifications_enabled: bool = True

    # Additional contact
    secondary_email: EmailStr | None = None
    mobile_phone: str | None = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$", max_length=20)
    work_phone: str | None = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$", max_length=20)

    @field_validator("locale")
    @classmethod
    def validate_locale(cls, v: str) -> str:
        """Ensure locale format is correct."""
        parts = v.split("-")
        if len(parts) == 2:
            return f"{parts[0].lower()}-{parts[1].upper()}"
        return v


class ContactProfile(TypedJSONSchema):
    """Contact information profile for external contacts."""

    # Name
    first_name: str | None = Field(None, max_length=50)
    last_name: str | None = Field(None, max_length=50)
    company: str | None = Field(None, max_length=100)
    job_title: str | None = Field(None, max_length=100)

    # Contact details
    email: EmailStr | None = None
    phone: str | None = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$", max_length=20)
    mobile: str | None = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$", max_length=20)
    fax: str | None = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$", max_length=20)

    # Address
    address: Address | None = None

    # Preferences
    preferred_contact: Literal["email", "phone", "sms"] = "email"
    do_not_contact: bool = False

    # Social/Web
    linkedin: HttpUrl | None = None
    twitter: str | None = Field(None, pattern="^@?[a-zA-Z0-9_]{1,15}$")
    website: HttpUrl | None = None

    @field_validator("twitter")
    @classmethod
    def validate_twitter(cls, v: str | None) -> str | None:
        """Ensure Twitter handle format."""
        if v and not v.startswith("@"):
            return f"@{v}"
        return v


# Registry of available profile types
PROFILE_TYPES: dict[str, type[TypedJSONSchema]] = {
    "basic": BasicProfile,
    "organization": OrganizationProfile,
    "user": UserProfile,
    "contact": ContactProfile,
}
