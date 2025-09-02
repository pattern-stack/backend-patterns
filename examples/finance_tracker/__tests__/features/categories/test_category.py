"""Comprehensive tests for Category entity and CategoryService.

Tests cover:
- Model functionality (CategoricalPattern integration, hierarchy, validation)
- Service operations (CRUD, default creation, query methods)
- Schema validation (input/output serialization)
- Integration scenarios (database operations, relationships)
"""

from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from examples.finance_tracker.features.categories.models import Category
from examples.finance_tracker.features.categories.schemas.input import (
    CategoryCreate,
    CategoryUpdate,
)
from examples.finance_tracker.features.categories.schemas.output import (
    CategoryResponse,
    CategoryTreeResponse,
)
from examples.finance_tracker.features.categories.service import CategoryService
from examples.finance_tracker.features.households.models import Household
from pattern_stack.testing.base import BaseServiceTest


class TestCategoryModel:
    """Test Category model functionality."""

    @pytest.mark.unit
    def test_category_model_inheritance(self):
        """Test Category properly inherits from CategoricalPattern."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        assert issubclass(Category, CategoricalPattern)
        assert Category.__tablename__ == "categories"

    @pytest.mark.unit
    def test_category_pattern_configuration(self):
        """Test Category Pattern configuration."""
        assert Category.Pattern.entity == "category"
        assert Category.Pattern.reference_prefix == "CAT"
        assert Category.Pattern.track_changes is True
        assert Category.Pattern.change_retention == "365d"

    @pytest.mark.unit
    def test_category_properties(self, test_household: Household):
        """Test Category computed properties."""
        # Test parent category
        parent = Category(
            household_id=test_household.id,
            name="Food",
            slug="food",
            category_type="EXPENSE",
            parent_id=None,  # Parent category
        )

        assert parent.is_parent is True
        assert parent.level == 1

        # Test child category
        child = Category(
            household_id=test_household.id,
            name="Groceries",
            slug="groceries",
            category_type="EXPENSE",
            parent_id=parent.id,  # Child category
        )

        assert child.is_parent is False
        assert child.level == 2

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_category_creation_with_database(
        self, db: AsyncSession, test_household: Household
    ):
        """Test category creation with database persistence."""
        category = Category(
            household_id=test_household.id,
            name="Test Category",
            slug="test-category",
            category_type="EXPENSE",
            description="Test description",
            color="#FF5733",
            icon="fa-test",
            display_order=5,
            default_budget_amount=Decimal("500.00"),
        )

        db.add(category)
        await db.commit()
        await db.refresh(category)

        # Verify database persistence
        assert category.id is not None
        assert category.reference_number.startswith("CAT-")
        assert category.household_id == test_household.id
        assert category.name == "Test Category"
        assert category.slug == "test-category"
        assert category.category_type == "EXPENSE"
        assert category.description == "Test description"
        assert category.color == "#FF5733"
        assert category.icon == "fa-test"
        assert category.display_order == 5
        assert category.default_budget_amount == Decimal("500.00")
        assert category.created_at is not None

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_category_hierarchy_relationships(
        self, db: AsyncSession, test_household: Household
    ):
        """Test parent-child relationships in database."""
        # Create parent category
        parent = Category(
            household_id=test_household.id,
            name="Housing",
            slug="housing",
            category_type="EXPENSE",
        )
        db.add(parent)
        await db.commit()
        await db.refresh(parent)

        # Create child category
        child = Category(
            household_id=test_household.id,
            parent_id=parent.id,
            name="Rent",
            slug="rent",
            category_type="EXPENSE",
        )
        db.add(child)
        await db.commit()
        await db.refresh(child)

        # Verify relationships
        assert parent.is_parent is True
        assert child.is_parent is False
        assert child.parent_id == parent.id


class TestCategoryService(BaseServiceTest):
    """Test CategoryService functionality."""

    @pytest.mark.unit
    async def test_service_create_category(
        self,
        db: AsyncSession,
        category_service: CategoryService,
        test_household: Household,
    ):
        """Test basic category creation through service."""
        create_data = CategoryCreate(
            household_id=test_household.id,
            name="Transportation",
            slug="transportation",
            category_type="EXPENSE",
            description="Transportation expenses",
            color="#17A2B8",
            icon="fa-car",
        )

        category = await category_service.create(db, create_data)

        assert category.id is not None
        assert category.household_id == test_household.id
        assert category.name == "Transportation"
        assert category.slug == "transportation"
        assert category.category_type == "EXPENSE"
        assert category.reference_number.startswith("CAT-")

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_create_default_categories(
        self,
        db: AsyncSession,
        category_service: CategoryService,
        test_household: Household,
    ):
        """Test default category creation."""
        categories = await category_service.create_default_categories(
            db, test_household.id
        )

        # Should create 5 parent + 14 child categories = 19 total
        assert len(categories) == 19

        # Check parent categories exist
        parent_names = [cat.name for cat in categories if cat.is_parent]
        assert "Income" in parent_names
        assert "Food" in parent_names
        assert "Housing" in parent_names
        assert "Transportation" in parent_names
        assert "Transfers" in parent_names

        # Check child categories exist
        child_names = [cat.name for cat in categories if not cat.is_parent]
        assert "Salary" in child_names
        assert "Groceries" in child_names
        assert "Rent/Mortgage" in child_names
        assert "Gas" in child_names
        assert "Between Accounts" in child_names

        # Verify category types are set correctly
        income_categories = [cat for cat in categories if cat.category_type == "INCOME"]
        expense_categories = [
            cat for cat in categories if cat.category_type == "EXPENSE"
        ]
        transfer_categories = [
            cat for cat in categories if cat.category_type == "TRANSFER"
        ]

        assert len(income_categories) == 4  # 1 parent + 3 children
        assert len(expense_categories) == 12  # 3 parents + 9 children
        assert len(transfer_categories) == 3  # 1 parent + 2 children

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_get_household_categories(
        self,
        db: AsyncSession,
        category_service: CategoryService,
        default_categories: list[Category],
    ):
        """Test retrieving categories by household."""
        household_id = default_categories[0].household_id

        # Get all categories
        all_categories = await category_service.get_household_categories(
            db, household_id
        )
        assert len(all_categories) == 19

        # Get only parent categories
        parent_categories = await category_service.get_household_categories(
            db, household_id, parent_only=True
        )
        assert len(parent_categories) == 5
        assert all(cat.is_parent for cat in parent_categories)

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_get_subcategories(
        self,
        db: AsyncSession,
        category_service: CategoryService,
        default_categories: list[Category],
    ):
        """Test retrieving subcategories of a parent."""
        # Find the Food parent category
        food_parent = next(
            cat for cat in default_categories if cat.name == "Food" and cat.is_parent
        )

        subcategories = await category_service.get_subcategories(db, food_parent.id)

        # Should have 3 food subcategories
        assert len(subcategories) == 3
        assert all(not cat.is_parent for cat in subcategories)
        assert all(cat.parent_id == food_parent.id for cat in subcategories)

        subcat_names = [cat.name for cat in subcategories]
        assert "Groceries" in subcat_names
        assert "Restaurants" in subcat_names
        assert "Coffee Shops" in subcat_names

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_get_by_type(
        self,
        db: AsyncSession,
        category_service: CategoryService,
        default_categories: list[Category],
    ):
        """Test retrieving categories by type."""
        household_id = default_categories[0].household_id

        # Get expense categories
        expense_categories = await category_service.get_by_type(
            db, household_id, "EXPENSE"
        )
        # 3 parent expense categories + 9 child expense categories
        assert len(expense_categories) == 12
        assert all(cat.category_type == "EXPENSE" for cat in expense_categories)

        # Get income categories
        income_categories = await category_service.get_by_type(
            db, household_id, "INCOME"
        )
        assert len(income_categories) == 4
        assert all(cat.category_type == "INCOME" for cat in income_categories)

        # Get transfer categories
        transfer_categories = await category_service.get_by_type(
            db, household_id, "TRANSFER"
        )
        assert len(transfer_categories) == 3
        assert all(cat.category_type == "TRANSFER" for cat in transfer_categories)

    @pytest.mark.unit
    async def test_service_update_category(
        self,
        db: AsyncSession,
        category_service: CategoryService,
        parent_category: Category,
    ):
        """Test category updates through service."""
        update_data = CategoryUpdate(
            name="Updated Food Category",
            description="Updated description",
            color="#FF0000",
            display_order=10,
        )

        updated_category = await category_service.update(
            db, parent_category.id, update_data
        )

        assert updated_category.name == "Updated Food Category"
        assert updated_category.description == "Updated description"
        assert updated_category.color == "#FF0000"
        assert updated_category.display_order == 10
        # Verify unchanged fields
        assert updated_category.slug == parent_category.slug
        assert updated_category.category_type == parent_category.category_type

    @pytest.mark.unit
    async def test_service_delete_category(
        self,
        db: AsyncSession,
        category_service: CategoryService,
        child_category: Category,
    ):
        """Test category deletion through service."""
        category_id = child_category.id

        # Delete the category (hard delete since CategoricalPattern uses is_active for soft delete)
        result = await category_service.delete(db, category_id, soft=False)
        assert result is True

        # Verify category is deleted
        deleted_category = await category_service.get(db, category_id)
        assert deleted_category is None


class TestCategorySchemas:
    """Test Category input and output schemas."""

    @pytest.mark.unit
    def test_category_create_schema_validation(self, test_household: Household):
        """Test CategoryCreate schema validation."""
        # Valid data
        valid_data = {
            "household_id": test_household.id,
            "name": "Test Category",
            "slug": "test-category",
            "category_type": "EXPENSE",
            "description": "Test description",
            "color": "#FF5733",
            "icon": "fa-test",
            "display_order": 1,
            "default_budget_amount": Decimal("100.00"),
        }

        schema = CategoryCreate(**valid_data)
        assert schema.household_id == test_household.id
        assert schema.name == "Test Category"
        assert schema.slug == "test-category"
        assert schema.category_type == "EXPENSE"

    @pytest.mark.unit
    def test_category_create_schema_validation_errors(self, test_household: Household):
        """Test CategoryCreate validation errors."""
        # Test empty name
        with pytest.raises(ValueError, match="Category name cannot be empty"):
            CategoryCreate(
                household_id=test_household.id,
                name="   ",  # Just whitespace
                slug="test",
                category_type="EXPENSE",
            )

        # Test invalid slug
        with pytest.raises(ValueError, match="lowercase letters, numbers, and hyphens"):
            CategoryCreate(
                household_id=test_household.id,
                name="Test",
                slug="Test Category!",  # Invalid characters
                category_type="EXPENSE",
            )

        # Test invalid color
        with pytest.raises(ValueError):
            CategoryCreate(
                household_id=test_household.id,
                name="Test",
                slug="test",
                category_type="EXPENSE",
                color="invalid-color",
            )

        # Test negative budget amount
        with pytest.raises(ValueError, match="cannot be negative"):
            CategoryCreate(
                household_id=test_household.id,
                name="Test",
                slug="test",
                category_type="EXPENSE",
                default_budget_amount=Decimal("-100.00"),
            )

    @pytest.mark.unit
    def test_category_response_schema(self, parent_category: Category):
        """Test CategoryResponse schema serialization."""
        response = CategoryResponse.model_validate(parent_category)

        assert response.id == parent_category.id
        assert response.reference_number == parent_category.reference_number
        assert response.household_id == parent_category.household_id
        assert response.name == parent_category.name
        assert response.slug == parent_category.slug
        assert response.category_type == parent_category.category_type
        assert response.is_parent == parent_category.is_parent
        assert response.level == parent_category.level

    @pytest.mark.unit
    def test_category_tree_response_schema(
        self, parent_category: Category, child_category: Category
    ):
        """Test CategoryTreeResponse with children."""
        tree_response = CategoryTreeResponse.model_validate(parent_category)
        tree_response.children = [CategoryResponse.model_validate(child_category)]

        assert tree_response.child_count == 1
        assert tree_response.has_children is True
        assert len(tree_response.children) == 1
        assert tree_response.children[0].name == child_category.name


class TestCategoryIntegration(BaseServiceTest):
    """Integration tests for complete Category workflows."""

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_full_category_lifecycle(
        self,
        db: AsyncSession,
        category_service: CategoryService,
        test_household: Household,
    ):
        """Test complete category lifecycle: create, read, update, delete."""
        # Create
        create_data = CategoryCreate(
            household_id=test_household.id,
            name="Lifecycle Test",
            slug="lifecycle-test",
            category_type="EXPENSE",
            description="Testing full lifecycle",
        )
        category = await category_service.create(db, create_data)
        assert category.id is not None

        # Read
        retrieved = await category_service.get(db, category.id)
        assert retrieved is not None
        assert retrieved.name == "Lifecycle Test"

        # Update
        update_data = CategoryUpdate(name="Updated Lifecycle Test")
        updated = await category_service.update(db, category.id, update_data)
        assert updated.name == "Updated Lifecycle Test"

        # Delete (hard delete)
        deleted = await category_service.delete(db, category.id, soft=False)
        assert deleted is True

        # Verify deletion
        final_check = await category_service.get(db, category.id)
        assert final_check is None

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_household_category_isolation(
        self, db: AsyncSession, category_service: CategoryService
    ):
        """Test that categories are properly isolated by household."""
        # Create two households
        household1 = Household(display_name="Household 1")
        household2 = Household(display_name="Household 2")
        db.add_all([household1, household2])
        await db.commit()
        await db.refresh(household1)
        await db.refresh(household2)

        # Create categories for each household
        await category_service.create_default_categories(db, household1.id)
        await category_service.create_default_categories(db, household2.id)

        # Verify isolation
        h1_categories = await category_service.get_household_categories(
            db, household1.id
        )
        h2_categories = await category_service.get_household_categories(
            db, household2.id
        )

        assert len(h1_categories) == 19
        assert len(h2_categories) == 19
        assert all(cat.household_id == household1.id for cat in h1_categories)
        assert all(cat.household_id == household2.id for cat in h2_categories)

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_category_reference_number_uniqueness(
        self, db: AsyncSession, test_household: Household
    ):
        """Test that category reference numbers are unique."""
        categories = []

        # Create multiple categories
        for i in range(10):
            category = Category(
                household_id=test_household.id,
                name=f"Test Category {i}",
                slug=f"test-category-{i}",
                category_type="EXPENSE",
            )
            db.add(category)
            categories.append(category)

        await db.commit()

        # Refresh to get generated reference numbers
        for category in categories:
            await db.refresh(category)

        # Verify all reference numbers are unique
        ref_numbers = [cat.reference_number for cat in categories]
        assert len(ref_numbers) == len(set(ref_numbers))  # All unique
        assert all(ref.startswith("CAT-") for ref in ref_numbers)
