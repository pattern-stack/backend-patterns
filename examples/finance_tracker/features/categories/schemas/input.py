"""Category input schemas for creation and updates."""

import re
from decimal import Decimal
from typing import ClassVar, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

# Category type enumeration for transaction classification
CategoryType = Literal["EXPENSE", "INCOME", "TRANSFER"]


class CategoryCreate(BaseModel):
    """Schema for creating a new category."""

    # Configurable limits for budget validation
    MAX_BUDGET_AMOUNT: ClassVar[Decimal] = Decimal("999999.99")

    household_id: UUID = Field(
        ..., description="UUID of the household that owns this category"
    )

    name: str = Field(..., min_length=1, max_length=255, description="Category name")

    slug: str = Field(
        ..., min_length=1, max_length=255, description="URL-safe identifier"
    )

    parent_id: UUID | None = Field(
        default=None, description="Parent category UUID for hierarchy"
    )

    category_type: CategoryType = Field(
        ..., description="Transaction type: EXPENSE, INCOME, TRANSFER"
    )

    description: str | None = Field(
        default=None, max_length=1000, description="Optional category description"
    )

    color: str | None = Field(
        default=None,
        pattern="^#[0-9A-Fa-f]{6}$",
        description="Hex color code for UI display",
    )

    icon: str | None = Field(
        default=None, max_length=50, description="Icon identifier for UI display"
    )

    display_order: int = Field(
        default=0, description="Sort order for display within parent/household"
    )

    default_budget_amount: Decimal | None = Field(
        default=None, description="Default budget amount for this category"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate category name is not just whitespace."""
        if not v.strip():
            raise ValueError("Category name cannot be empty or just whitespace")
        return v.strip()

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, v: str) -> str:
        """Validate slug format for URL safety."""
        if not v.strip():
            raise ValueError("Category slug cannot be empty or just whitespace")

        slug = v.strip().lower()

        # Check for basic URL-safe pattern (letters, numbers, hyphens)
        if not re.match(r"^[a-z0-9-]+$", slug):
            raise ValueError(
                "Category slug must contain only lowercase letters, numbers, and hyphens"
            )

        return slug

    @field_validator("default_budget_amount")
    @classmethod
    def validate_budget_amount(cls, v: Decimal | None) -> Decimal | None:
        """Validate budget amount is reasonable."""
        if v is not None:
            if v < Decimal("0.00"):
                raise ValueError("Default budget amount cannot be negative")
            if v > cls.MAX_BUDGET_AMOUNT:
                raise ValueError(
                    f"Default budget amount cannot exceed {cls.MAX_BUDGET_AMOUNT}"
                )
        return v


class CategoryUpdate(BaseModel):
    """Schema for updating an existing category."""

    # Use the same configurable budget limit as creation schema
    MAX_BUDGET_AMOUNT: ClassVar[Decimal] = CategoryCreate.MAX_BUDGET_AMOUNT

    name: str | None = Field(
        default=None, min_length=1, max_length=255, description="Updated category name"
    )

    slug: str | None = Field(
        default=None, min_length=1, max_length=255, description="Updated slug"
    )

    description: str | None = Field(
        default=None, max_length=1000, description="Updated description"
    )

    color: str | None = Field(
        default=None, pattern="^#[0-9A-Fa-f]{6}$", description="Updated hex color code"
    )

    icon: str | None = Field(
        default=None, max_length=50, description="Updated icon identifier"
    )

    is_active: bool | None = Field(default=None, description="Updated active status")

    display_order: int | None = Field(default=None, description="Updated sort order")

    default_budget_amount: Decimal | None = Field(
        default=None, description="Updated default budget amount"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str | None) -> str | None:
        """Validate category name if provided."""
        if v is not None and not v.strip():
            raise ValueError("Category name cannot be empty or just whitespace")
        return v.strip() if v is not None else None

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, v: str | None) -> str | None:
        """Validate slug format if provided."""
        if v is not None:
            if not v.strip():
                raise ValueError("Category slug cannot be empty or just whitespace")

            slug = v.strip().lower()

            # Check for basic URL-safe pattern
            if not re.match(r"^[a-z0-9-]+$", slug):
                raise ValueError(
                    "Category slug must contain only lowercase letters, numbers, and hyphens"
                )

            return slug
        return None

    @field_validator("default_budget_amount")
    @classmethod
    def validate_budget_amount(cls, v: Decimal | None) -> Decimal | None:
        """Validate budget amount if provided."""
        if v is not None:
            if v < Decimal("0.00"):
                raise ValueError("Default budget amount cannot be negative")
            if v > cls.MAX_BUDGET_AMOUNT:
                raise ValueError(
                    f"Default budget amount cannot exceed {cls.MAX_BUDGET_AMOUNT}"
                )
        return v
