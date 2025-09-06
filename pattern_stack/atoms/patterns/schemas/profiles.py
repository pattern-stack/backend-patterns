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

    notes: str | None = Field(
        None,
        max_length=2000,
        description="Freeform notes about the entity (<=2000 chars)",
    )
    tags: list[str] = Field(
        default_factory=list, description="Lightweight labels for filtering and search"
    )
    custom_fields: dict[str, Any] = Field(
        default_factory=dict, description="Arbitrary key/value pairs for extensions"
    )


class OrganizationProfile(TypedJSONSchema):
    """Organization-specific profile data."""

    # Company information
    industry: str | None = Field(
        None,
        max_length=100,
        description="Primary industry classification (e.g., Technology, Finance)",
    )
    size: Literal["small", "medium", "large", "enterprise"] | None = Field(
        default=None, description="Organization size bucket"
    )
    website: HttpUrl | None = Field(default=None, description="Public website URL")
    description: str | None = Field(
        None, max_length=500, description="Short organization description (<=500 chars)"
    )

    # Business settings
    timezone: str = Field(default="UTC", description="IANA timezone name (e.g., UTC)")
    currency: str = Field(
        default="USD",
        pattern="^[A-Z]{3}$",
        description="Default ISO 4217 currency code (3 letters)",
    )
    fiscal_year_start: int | None = Field(
        None, ge=1, le=12, description="Month number when fiscal year starts (1-12)"
    )

    # Contact information
    main_phone: str | None = Field(
        None,
        pattern=r"^\+?[\d\s\-\(\)]+$",
        max_length=20,
        description="Primary organization phone number",
    )
    support_email: EmailStr | None = Field(
        default=None, description="Support contact email"
    )
    billing_email: EmailStr | None = Field(
        default=None, description="Billing contact email"
    )

    # Address
    headquarters: Address | None = Field(
        default=None, description="Headquarters mailing address"
    )

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        """Ensure currency code is uppercase."""
        return v.upper()


class UserProfile(TypedJSONSchema):
    """User-specific profile data."""

    # Personal information
    first_name: str | None = Field(None, max_length=50, description="First name")
    last_name: str | None = Field(None, max_length=50, description="Last name")
    middle_name: str | None = Field(None, max_length=50, description="Middle name")
    title: str | None = Field(None, max_length=100, description="Role or job title")
    bio: str | None = Field(
        None, max_length=500, description="Short biography or profile blurb"
    )

    # Preferences
    timezone: str = Field(default="UTC", description="IANA timezone")
    locale: str = Field(
        default="en-US",
        pattern="^[a-z]{2}-[A-Z]{2}$",
        description="BCP 47 locale (e.g., en-US)",
    )
    theme: Literal["light", "dark", "auto"] = Field(
        default="auto", description="Preferred UI theme"
    )
    notifications_enabled: bool = Field(
        default=True, description="Enable product notifications"
    )

    # Additional contact
    secondary_email: EmailStr | None = Field(
        default=None, description="Secondary email address"
    )
    mobile_phone: str | None = Field(
        None,
        pattern=r"^\+?[\d\s\-\(\)]+$",
        max_length=20,
        description="Mobile phone number",
    )
    work_phone: str | None = Field(
        None,
        pattern=r"^\+?[\d\s\-\(\)]+$",
        max_length=20,
        description="Work phone number",
    )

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
    first_name: str | None = Field(None, max_length=50, description="First name")
    last_name: str | None = Field(None, max_length=50, description="Last name")
    company: str | None = Field(
        None, max_length=100, description="Company or organization"
    )
    job_title: str | None = Field(None, max_length=100, description="Job title or role")

    # Contact details
    email: EmailStr | None = Field(default=None, description="Email address")
    phone: str | None = Field(
        None,
        pattern=r"^\+?[\d\s\-\(\)]+$",
        max_length=20,
        description="Primary phone number",
    )
    mobile: str | None = Field(
        None,
        pattern=r"^\+?[\d\s\-\(\)]+$",
        max_length=20,
        description="Mobile phone number",
    )
    fax: str | None = Field(
        None,
        pattern=r"^\+?[\d\s\-\(\)]+$",
        max_length=20,
        description="Fax number",
    )

    # Address
    address: Address | None = Field(
        default=None, description="Mailing or street address"
    )

    # Preferences
    preferred_contact: Literal["email", "phone", "sms"] = Field(
        default="email", description="Preferred communication channel"
    )
    do_not_contact: bool = Field(
        default=False, description="Honor do-not-contact preference"
    )

    # Social/Web
    linkedin: HttpUrl | None = Field(default=None, description="LinkedIn profile URL")
    twitter: str | None = Field(
        None,
        pattern="^@?[a-zA-Z0-9_]{1,15}$",
        description="Twitter handle (with or without @)",
    )
    website: HttpUrl | None = Field(default=None, description="Personal website URL")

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
