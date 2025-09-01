"""Category output schemas for API responses."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from examples.finance_tracker.features.categories.schemas.input import CategoryType


class CategoryResponse(BaseModel):
    """Schema for category API responses."""

    # Core identifiers
    id: UUID = Field(..., description="Category UUID")
    reference_number: str = Field(
        ..., description="Generated reference number (e.g., CAT-2024-ABC123)"
    )

    # Relationships
    household_id: UUID = Field(..., description="UUID of the owning household")
    parent_id: UUID | None = Field(
        default=None, description="Parent category UUID for hierarchy"
    )

    # Basic category info from CategoricalPattern
    name: str = Field(..., description="Category name")
    slug: str = Field(..., description="URL-safe identifier")
    category_type: CategoryType = Field(..., description="Transaction classification")

    # Optional fields
    description: str | None = Field(default=None, description="Category description")
    color: str | None = Field(default=None, description="Hex color code for UI")
    icon: str | None = Field(default=None, description="Icon identifier for UI")

    # Management fields
    is_active: bool = Field(..., description="Whether category is active")
    display_order: int = Field(..., description="Sort order for display")

    # Budget integration
    default_budget_amount: Decimal | None = Field(
        default=None, description="Default budget amount"
    )

    # Timestamps
    created_at: datetime = Field(..., description="Category creation timestamp")
    updated_at: datetime | None = Field(
        default=None, description="Last update timestamp"
    )

    # Computed properties
    @property
    def is_parent(self) -> bool:
        """Check if this is a parent category."""
        return self.parent_id is None

    @property
    def level(self) -> int:
        """Get category hierarchy level (1 for parent, 2 for child)."""
        return 1 if self.is_parent else 2

    class Config:
        """Pydantic configuration."""

        from_attributes = True  # Enable ORM mode


class CategorySummary(BaseModel):
    """Lightweight category summary for lists and references."""

    id: UUID = Field(..., description="Category UUID")
    reference_number: str = Field(..., description="Category reference number")
    name: str = Field(..., description="Category name")
    slug: str = Field(..., description="URL-safe identifier")
    category_type: CategoryType = Field(..., description="Transaction classification")
    parent_id: UUID | None = Field(default=None, description="Parent category UUID")
    color: str | None = Field(default=None, description="Hex color code")
    icon: str | None = Field(default=None, description="Icon identifier")
    is_active: bool = Field(..., description="Whether category is active")

    # Computed properties
    @property
    def is_parent(self) -> bool:
        """Check if this is a parent category."""
        return self.parent_id is None

    @property
    def level(self) -> int:
        """Get category hierarchy level."""
        return 1 if self.is_parent else 2

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class CategoryTreeResponse(CategoryResponse):
    """Category with its subcategories for hierarchical display."""

    children: list[CategoryResponse] = Field(
        default_factory=list, description="Child categories"
    )

    @property
    def child_count(self) -> int:
        """Get count of direct children."""
        return len(self.children)

    @property
    def has_children(self) -> bool:
        """Check if category has child categories."""
        return len(self.children) > 0
