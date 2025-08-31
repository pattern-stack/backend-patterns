"""Input schemas for Household operations."""

from typing import Any, ClassVar

from pydantic import BaseModel, Field


class HouseholdCreate(BaseModel):
    """Schema for creating a household."""

    display_name: str = Field(
        ..., min_length=1, max_length=255, description="Household display name"
    )
    email: str | None = Field(
        None, max_length=320, description="Contact email for household"
    )
    phone: str | None = Field(
        None, max_length=20, description="Contact phone for household"
    )
    profile_data: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional household metadata (description, settings, etc.)",
    )

    class Config:
        """Pydantic configuration."""

        json_schema_extra: ClassVar = {
            "example": {
                "display_name": "Smith Family",
                "email": "smithfamily@example.com",
                "phone": "+1-555-0123",
                "profile_data": {
                    "description": "The Smith family household",
                    "members_count": 4,
                    "primary_currency": "USD",
                },
            }
        }


class HouseholdUpdate(BaseModel):
    """Schema for updating a household."""

    display_name: str | None = Field(
        None, min_length=1, max_length=255, description="Household display name"
    )
    email: str | None = Field(
        None, max_length=320, description="Contact email for household"
    )
    phone: str | None = Field(
        None, max_length=20, description="Contact phone for household"
    )
    profile_data: dict[str, Any] | None = Field(
        None, description="Additional household metadata"
    )
