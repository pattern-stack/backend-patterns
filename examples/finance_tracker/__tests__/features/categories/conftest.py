"""Test fixtures for categories feature tests."""

from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from examples.finance_tracker.features.categories.models import Category
from examples.finance_tracker.features.categories.schemas.input import CategoryCreate
from examples.finance_tracker.features.categories.service import CategoryService
from examples.finance_tracker.features.households.models import Household

# Import database fixtures to make them available in this test module
from pattern_stack.testing.fixtures.database import (  # noqa: F401
    async_engine,
    database_url,
    db,
    postgres_container,
)


@pytest.fixture
def async_session(db: AsyncSession) -> AsyncSession:  # noqa: F811
    """Alias db fixture as async_session for BaseServiceTest compatibility."""
    return db


@pytest.fixture
def category_service() -> CategoryService:
    """Provide CategoryService instance."""
    return CategoryService()


@pytest.fixture
async def test_household(db: AsyncSession) -> Household:  # noqa: F811
    """Create a test household for category scoping."""
    household = Household(
        display_name="Test Household",
        email="test@example.com",
        profile_data={"description": "Test household for category tests"},
    )

    db.add(household)
    await db.commit()
    await db.refresh(household)

    return household


@pytest.fixture
def category_create_data(test_household: Household) -> dict:
    """Provide basic category creation data."""
    return {
        "household_id": test_household.id,
        "name": "Test Category",
        "slug": "test-category",
        "category_type": "EXPENSE",
        "description": "Test category for unit tests",
        "color": "#FF5733",
        "icon": "fa-test",
        "display_order": 1,
    }


@pytest.fixture
async def parent_category(
    db: AsyncSession,  # noqa: F811
    test_household: Household,
    category_service: CategoryService,
) -> Category:
    """Create a test parent category."""
    create_data = CategoryCreate(
        household_id=test_household.id,
        name="Food",
        slug="food",
        category_type="EXPENSE",
        description="Food and dining expenses",
        color="#FF6B35",
        icon="fa-utensils",
        display_order=1,
    )

    return await category_service.create(db, create_data)


@pytest.fixture
async def child_category(
    db: AsyncSession,  # noqa: F811
    test_household: Household,
    parent_category: Category,
    category_service: CategoryService,
) -> Category:
    """Create a test child category."""
    create_data = CategoryCreate(
        household_id=test_household.id,
        parent_id=parent_category.id,
        name="Groceries",
        slug="groceries",
        category_type="EXPENSE",
        description="Grocery shopping",
        color="#FF8C42",
        icon="fa-shopping-cart",
        display_order=1,
    )

    return await category_service.create(db, create_data)


@pytest.fixture
async def default_categories(
    db: AsyncSession,  # noqa: F811
    test_household: Household,
    category_service: CategoryService,
) -> list[Category]:
    """Create full set of default categories for testing."""
    return await category_service.create_default_categories(db, test_household.id)


@pytest.fixture
def sample_default_category_data() -> list[dict]:
    """Provide sample data for default category creation testing."""
    return [
        {
            "name": "Income",
            "slug": "income",
            "category_type": "INCOME",
            "children": [
                {"name": "Salary", "slug": "salary"},
                {"name": "Other Income", "slug": "other-income"},
            ],
        },
        {
            "name": "Food",
            "slug": "food",
            "category_type": "EXPENSE",
            "children": [
                {"name": "Groceries", "slug": "groceries"},
                {"name": "Restaurants", "slug": "restaurants"},
            ],
        },
    ]


# Factory functions for test data generation


def category_factory(
    household_id: str | None = None,
    parent_id: str | None = None,
    category_type: str = "EXPENSE",
    **overrides,
) -> dict:
    """Factory function for creating category test data."""
    base_data = {
        "household_id": household_id or uuid4(),
        "name": f"Test Category {uuid4().hex[:6]}",
        "slug": f"test-category-{uuid4().hex[:6]}",
        "category_type": category_type,
        "description": "Generated test category",
        "color": "#FF5733",
        "icon": "fa-test",
        "display_order": 0,
    }

    if parent_id:
        base_data["parent_id"] = parent_id

    # Apply any overrides
    base_data.update(overrides)

    return base_data


def expense_category_factory(household_id: str | None = None, **overrides) -> dict:
    """Factory for expense categories."""
    return category_factory(
        household_id=household_id,
        category_type="EXPENSE",
        color="#DC3545",
        icon="fa-minus-circle",
        **overrides,
    )


def income_category_factory(household_id: str | None = None, **overrides) -> dict:
    """Factory for income categories."""
    return category_factory(
        household_id=household_id,
        category_type="INCOME",
        color="#28A745",
        icon="fa-plus-circle",
        **overrides,
    )
