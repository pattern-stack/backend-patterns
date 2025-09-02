"""Service for category operations.

Handles all category-related data operations including CRUD, hierarchy management,
and default category creation for new households.
"""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from examples.finance_tracker.features.categories.models import Category
from examples.finance_tracker.features.categories.schemas.input import (
    CategoryCreate,
    CategoryUpdate,
)
from pattern_stack.atoms.patterns.services import BaseService


class CategoryService(BaseService[Category, CategoryCreate, CategoryUpdate]):
    """Service for category operations.

    Extends BaseService with category-specific operations for hierarchy management
    and default category creation.
    """

    # Specify the model class for BaseService
    model = Category

    # ============================================================
    # Custom Business Logic Methods
    # ============================================================

    async def create_default_categories(
        self, db: AsyncSession, household_id: UUID
    ) -> list[Category]:
        """Create default categories for a new household.

        Creates a complete two-level hierarchy with parent categories and
        their typical subcategories for expense, income, and transfer types.

        Rationale: The curated set contains 19 categories (5 parents + 14 children)
        that cover the most common personal finance workflows out of the box:
        - Income (1 parent + 3 children)
        - Expense (3 parents x 3 children each = 9 children, plus the 3 parents)
        - Transfers (1 parent + 2 children)
        This balances immediate usability with a simple two-level hierarchy.

        Args:
            db: Database session
            household_id: UUID of the household to create categories for

        Returns:
            List of all created categories (parents and children)
        """
        default_categories = [
            # Income categories
            {
                "name": "Income",
                "slug": "income",
                "category_type": "INCOME",
                "display_order": 1,
                "color": "#28a745",
                "icon": "fa-dollar-sign",
                "children": [
                    {"name": "Salary", "slug": "salary", "display_order": 1},
                    {"name": "Investments", "slug": "investments", "display_order": 2},
                    {
                        "name": "Other Income",
                        "slug": "other-income",
                        "display_order": 3,
                    },
                ],
            },
            # Expense categories
            {
                "name": "Food",
                "slug": "food",
                "category_type": "EXPENSE",
                "display_order": 2,
                "color": "#fd7e14",
                "icon": "fa-utensils",
                "children": [
                    {"name": "Groceries", "slug": "groceries", "display_order": 1},
                    {"name": "Restaurants", "slug": "restaurants", "display_order": 2},
                    {
                        "name": "Coffee Shops",
                        "slug": "coffee-shops",
                        "display_order": 3,
                    },
                ],
            },
            {
                "name": "Housing",
                "slug": "housing",
                "category_type": "EXPENSE",
                "display_order": 3,
                "color": "#6f42c1",
                "icon": "fa-home",
                "children": [
                    {
                        "name": "Rent/Mortgage",
                        "slug": "rent-mortgage",
                        "display_order": 1,
                    },
                    {"name": "Utilities", "slug": "utilities", "display_order": 2},
                    {"name": "Insurance", "slug": "insurance", "display_order": 3},
                ],
            },
            {
                "name": "Transportation",
                "slug": "transportation",
                "category_type": "EXPENSE",
                "display_order": 4,
                "color": "#17a2b8",
                "icon": "fa-car",
                "children": [
                    {"name": "Gas", "slug": "gas", "display_order": 1},
                    {
                        "name": "Public Transit",
                        "slug": "public-transit",
                        "display_order": 2,
                    },
                    {"name": "Maintenance", "slug": "maintenance", "display_order": 3},
                ],
            },
            # Transfer category
            {
                "name": "Transfers",
                "slug": "transfers",
                "category_type": "TRANSFER",
                "display_order": 5,
                "color": "#6c757d",
                "icon": "fa-exchange-alt",
                "children": [
                    {
                        "name": "Between Accounts",
                        "slug": "between-accounts",
                        "display_order": 1,
                    },
                    {"name": "Savings", "slug": "savings", "display_order": 2},
                ],
            },
        ]

        created = []

        for parent_data in default_categories:
            # Extract children before creating parent
            children_data = parent_data.pop("children", [])

            # Create parent category
            parent_create_data = CategoryCreate(
                household_id=household_id,
                **parent_data,
            )
            parent = await self.create(db, parent_create_data)
            created.append(parent)

            # Create child categories
            for child_data in children_data:
                child_create_data = CategoryCreate(
                    household_id=household_id,
                    parent_id=parent.id,
                    category_type=parent_data["category_type"],  # Inherit from parent
                    **child_data,
                )
                child = await self.create(db, child_create_data)
                created.append(child)

        return created

    async def get_household_categories(
        self,
        db: AsyncSession,
        household_id: UUID,
        parent_only: bool = False,
    ) -> list[Category]:
        """Get all categories for a household.

        Args:
            db: Database session
            household_id: Household UUID to filter by
            parent_only: If True, return only parent categories (parent_id is None)

        Returns:
            List of categories ordered by display_order
        """
        filters = {"household_id": household_id}
        if parent_only:
            filters["parent_id"] = None

        categories, _ = await self.list(db, filters=filters, limit=1000)
        return categories

    async def get_subcategories(
        self, db: AsyncSession, parent_id: UUID
    ) -> list[Category]:
        """Get all subcategories of a parent category.

        Args:
            db: Database session
            parent_id: Parent category UUID

        Returns:
            List of child categories ordered by display_order
        """
        filters = {"parent_id": parent_id}
        subcategories, _ = await self.list(db, filters=filters, limit=1000)
        return subcategories

    async def get_by_type(
        self,
        db: AsyncSession,
        household_id: UUID,
        category_type: str,
    ) -> list[Category]:
        """Get categories by type for a household.

        Args:
            db: Database session
            household_id: Household UUID to filter by
            category_type: Category type (EXPENSE, INCOME, TRANSFER)

        Returns:
            List of matching categories ordered by display_order
        """
        filters = {"household_id": household_id, "category_type": category_type}
        categories, _ = await self.list(db, filters=filters, limit=1000)
        return categories

    # ============================================================
    # Notes from Implementation
    # ============================================================

    # BaseService provides these methods automatically:
    # - create(db, data: CategoryCreate) -> Category
    # - get(db, id: UUID) -> Category | None
    # - update(db, id: UUID, data: CategoryUpdate) -> Category
    # - delete(db, id: UUID, soft: bool = True) -> bool
    # - list(db, offset: int = 0, limit: int = 100, **filters) -> tuple[list[Category], int]
    # - exists(db, **filters) -> bool
    # - count(db, **filters) -> int

    # The CategoricalPattern provides:
    # - Automatic slug generation from name
    # - Reference number generation (CAT-2024-ABC123)
    # - Color validation and sanitization
    # - Change tracking for audit trails
    # - is_active field for soft disable functionality
