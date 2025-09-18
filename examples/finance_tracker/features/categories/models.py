"""Category model for finance tracker.

Implements the Category entity using CategoricalPattern to provide hierarchical
categorization for transactions (expenses, income, transfers).
"""

from decimal import Decimal
from uuid import UUID

from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns import CategoricalPattern


class Category(CategoricalPattern):
    """Category entity for hierarchical transaction classification.

    Uses CategoricalPattern for classification functionality (slug, color, icon, etc.)
    and adds finance-specific fields for hierarchy and transaction categorization.

    Supports two-level hierarchy:
    - Parent categories: Food, Housing, Income (parent_id = None)
    - Child categories: Groceries, Rent, Salary (parent_id = parent.id)

    CategoricalPattern provides: name, slug, description, color, icon, is_active,
    sort_order, reference_number with "CAT" prefix.
    """

    __tablename__ = "categories"

    class Pattern:
        """Pattern configuration for Category."""

        entity = "category"
        reference_prefix = "CAT"  # Generates: CAT-2024-ABC123

        # Change tracking for category modifications
        track_changes = True
        change_retention = "365d"

    # Additional fields beyond CategoricalPattern

    # Household scoping - categories belong to specific households
    household_id: Mapped[UUID] = mapped_column(
        ForeignKey("households.id"),
        nullable=False,
        index=True,
        comment="Household that owns this category",
    )

    # Self-referencing hierarchy for parent-child relationships
    parent_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("categories.id"),
        nullable=True,
        index=True,
        comment="Parent category for hierarchical organization",
    )

    # Business classification for transaction flow direction
    category_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        comment="Transaction type: EXPENSE, INCOME, TRANSFER",
    )

    # Display ordering within household and parent (overrides CategoricalPattern.sort_order)
    display_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Sort order for display within parent/household",
    )

    # Budget integration (for future budget features)
    default_budget_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2),
        nullable=True,
        comment="Default budget amount for this category",
    )

    @property
    def is_parent(self) -> bool:
        """Check if this is a parent category (top-level).

        Returns:
            True if this category has no parent (parent_id is None)
        """
        return self.parent_id is None

    @property
    def level(self) -> int:
        """Get category hierarchy level.

        Returns:
            1 for parent categories, 2 for child categories
        """
        return 1 if self.is_parent else 2
