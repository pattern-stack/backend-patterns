"""Test suite for CategoricalPattern implementation.

This module implements comprehensive tests for the CategoricalPattern class
using Test-Driven Development (TDD) methodology. Tests are written before
implementation to drive the design.
"""

from typing import ClassVar
from unittest.mock import Mock

import pytest
from sqlalchemy.exc import IntegrityError

from pattern_stack.atoms.events import EventCategory

# Import the abstract CategoricalPattern
from pattern_stack.atoms.patterns import CategoricalPattern as BaseCategoricalPattern


# Create a concrete implementation for testing
class CategoricalPattern(BaseCategoricalPattern):
    """Concrete implementation of CategoricalPattern for testing."""

    __tablename__ = "categories"


@pytest.mark.unit
class TestCategoricalPatternDefinition:
    """Test CategoricalPattern class definition and inheritance."""

    def test_categorical_pattern_exists(self):
        """CategoricalPattern class should exist and be importable."""
        # RED: This import will fail initially
        from pattern_stack.atoms.patterns import CategoricalPattern

        assert CategoricalPattern is not None

    def test_inherits_from_base_pattern(self):
        """CategoricalPattern should inherit from BasePattern, not EventPattern."""
        from pattern_stack.atoms.patterns import BasePattern, CategoricalPattern

        # Should inherit from BasePattern
        assert issubclass(CategoricalPattern, BasePattern)

        # Should NOT inherit from EventPattern (no state management needed)
        from pattern_stack.atoms.patterns import EventPattern

        assert not issubclass(CategoricalPattern, EventPattern)

    def test_has_required_classification_fields(self):
        """CategoricalPattern should have core classification fields."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Core classification fields
        assert hasattr(CategoricalPattern, "name")
        assert hasattr(CategoricalPattern, "slug")
        assert hasattr(CategoricalPattern, "description")

    def test_has_display_fields(self):
        """CategoricalPattern should have UI/display fields."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Display fields for UI
        assert hasattr(CategoricalPattern, "color")
        assert hasattr(CategoricalPattern, "icon")

    def test_has_management_fields(self):
        """CategoricalPattern should have management fields."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Management fields
        assert hasattr(CategoricalPattern, "is_active")
        assert hasattr(CategoricalPattern, "sort_order")

    def test_no_hierarchy_support(self):
        """CategoricalPattern should not have hierarchy support (use HierarchicalPattern instead)."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Should NOT have hierarchy support
        assert not hasattr(CategoricalPattern, "parent_id")

    def test_pattern_configuration(self):
        """CategoricalPattern should have correct Pattern configuration."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        assert hasattr(CategoricalPattern, "Pattern")
        pattern_config = CategoricalPattern.Pattern

        # Core configuration
        assert pattern_config.entity == "category"
        assert pattern_config.reference_prefix == "CAT"

        # Change tracking configuration
        assert pattern_config.track_changes is True
        assert pattern_config.change_retention == "365d"

        # Excluded fields from tracking
        assert "updated_at" in pattern_config.track_changes_exclude
        assert "sort_order" in pattern_config.track_changes_exclude

    def test_table_name_configuration(self):
        """CategoricalPattern should have correct table name."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        assert CategoricalPattern.__tablename__ == "categories"


@pytest.mark.unit
class TestCategoricalFieldValidation:
    """Test field constraints and validation for CategoricalPattern."""

    def test_name_field_required(self):
        """Name field should be required and raise error if missing."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Creating without name should raise ValueError
        with pytest.raises(ValueError, match="name is required"):
            CategoricalPattern()

    def test_name_field_max_length(self):
        """Name field should enforce max length of 255 characters."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Valid length
        valid_name = "A" * 255
        category = CategoricalPattern(name=valid_name)
        assert category.name == valid_name

        # Invalid length
        invalid_name = "A" * 256
        with pytest.raises(ValueError, match="exceeds maximum length"):
            CategoricalPattern(name=invalid_name)

    @pytest.mark.asyncio
    async def test_slug_uniqueness_constraint(self, db):
        """Slug field should enforce database-level uniqueness."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create first category with a slug
        cat1 = CategoricalPattern(name="Test Category", slug="test-slug")
        db.add(cat1)
        await db.commit()

        # Try to create second category with same slug
        cat2 = CategoricalPattern(name="Different Name", slug="test-slug")
        db.add(cat2)

        # Should raise IntegrityError on commit
        with pytest.raises(IntegrityError):
            await db.commit()

    def test_color_field_hex_validation(self):
        """Color field should validate hex color format."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Valid hex colors
        valid_colors = ["#FF5733", "#FFF", "#000000", "#abc123", None]
        for color in valid_colors:
            cat = CategoricalPattern(name="Test", color=color)
            assert cat.color == color

        # Invalid hex colors
        invalid_colors = ["red", "#GGGGGG", "FF5733", "#FF57333", "123456"]
        for color in invalid_colors:
            with pytest.raises(ValueError, match="Invalid hex color"):
                CategoricalPattern(name="Test", color=color)

    def test_icon_field_max_length(self):
        """Icon field should enforce max length of 50 characters."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Valid icon
        valid_icon = "fa-user-circle"
        cat = CategoricalPattern(name="Test", icon=valid_icon)
        assert cat.icon == valid_icon

        # Invalid length
        invalid_icon = "a" * 51
        with pytest.raises(ValueError, match="exceeds maximum length"):
            CategoricalPattern(name="Test", icon=invalid_icon)

    def test_sort_order_default_value(self):
        """Sort order should default to 0."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        category = CategoricalPattern(name="Test")
        assert category.sort_order == 0

    def test_is_active_default_value(self):
        """Is_active should default to True."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        category = CategoricalPattern(name="Test")
        assert category.is_active is True


@pytest.mark.unit
class TestCategoricalBusinessLogic:
    """Test CategoricalPattern business logic and methods."""

    def test_slug_auto_generation_from_name(self):
        """Slug should be auto-generated from name if not provided."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Basic slug generation
        cat1 = CategoricalPattern(name="Test Category Name")
        assert cat1.slug == "test-category-name"

        # With special characters
        cat2 = CategoricalPattern(name="Test & Category (2024)")
        assert cat2.slug == "test-category-2024"

        # With unicode characters
        cat3 = CategoricalPattern(name="Café & Résumé")
        assert cat3.slug == "cafe-resume"

        # With multiple spaces and dashes
        cat4 = CategoricalPattern(name="Test   --   Category")
        assert cat4.slug == "test-category"

    def test_slug_not_overwritten_if_provided(self):
        """Provided slug should not be overwritten by auto-generation."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        category = CategoricalPattern(name="Test Name", slug="custom-slug")
        assert category.slug == "custom-slug"

    @pytest.mark.asyncio
    async def test_unique_slug_globally(self, db):
        """Slug should be unique globally across all categories."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create first category with slug
        cat1 = CategoricalPattern(name="Category 1", slug="unique-slug")
        db.add(cat1)
        await db.commit()

        # Try to create second category with same slug
        cat2 = CategoricalPattern(name="Category 2", slug="unique-slug")

        # Validation should fail
        with pytest.raises(ValueError, match="Slug .* already exists"):
            await cat2.validate_unique_slug(db)

    def test_reference_number_generation(self):
        """Reference number should be generated with configured prefix."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        category = CategoricalPattern(name="Test")
        # Reference number is generated in __init__ with default prefix
        assert category.reference_number.startswith("CAT-")

    def test_reference_prefix_configurable(self):
        """Reference prefix should be configurable via Pattern class."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create subclass with custom prefix
        class CustomCategory(CategoricalPattern):
            class Pattern:
                entity = "custom_category"
                reference_prefix = "CUSTOM"
                track_changes = True
                change_retention = "365d"
                track_changes_exclude: ClassVar[list[str]] = [
                    "updated_at",
                    "sort_order",
                ]

        custom_cat = CustomCategory(name="Test")
        assert custom_cat.reference_number.startswith("CUSTOM-")

    def test_validate_method_exists(self):
        """CategoricalPattern should have a validate method."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        category = CategoricalPattern(name="Test")
        assert hasattr(category, "validate")
        assert callable(category.validate)


@pytest.mark.integration
class TestCategoricalChangeTracking:
    """Test change tracking integration for CategoricalPattern."""

    @pytest.mark.asyncio
    async def test_name_changes_are_tracked(self, db, mock_event_store: Mock):
        """Changes to name field should emit change events."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create category
        category = CategoricalPattern(name="Original Name")
        db.add(category)
        await db.commit()

        # Clear any creation events
        mock_event_store.emit.reset_mock()

        # Modify name
        category.name = "Updated Name"
        await db.commit()

        # Verify change event was emitted
        mock_event_store.emit.assert_called()

        # Find the CHANGE event
        change_events = [
            call[0][0]
            for call in mock_event_store.emit.call_args_list
            if hasattr(call[0][0], "event_category")
            and call[0][0].event_category == EventCategory.CHANGE
        ]

        assert len(change_events) > 0
        event_data = change_events[0]
        assert event_data.field_name == "name"
        assert event_data.old_value == "Original Name"
        assert event_data.new_value == "Updated Name"

    @pytest.mark.asyncio
    async def test_sort_order_changes_not_tracked(self, db, mock_event_store: Mock):
        """Changes to sort_order should not emit events (excluded field)."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create category
        category = CategoricalPattern(name="Test", sort_order=1)
        db.add(category)
        await db.commit()

        # Clear any creation events
        mock_event_store.emit.reset_mock()

        # Modify sort_order (excluded field)
        category.sort_order = 5
        await db.commit()

        # Check that no change event was emitted for sort_order
        change_events = [
            call[0][0]
            for call in mock_event_store.emit.call_args_list
            if hasattr(call[0][0], "field_name")
            and call[0][0].field_name == "sort_order"
        ]

        assert len(change_events) == 0

    @pytest.mark.asyncio
    async def test_creation_event_emitted(self, db, mock_event_store: Mock):
        """Creating a new category should emit a creation event."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create category
        category = CategoricalPattern(
            name="New Category", slug="new-cat", color="#FF0000"
        )
        db.add(category)
        await db.commit()

        # Verify creation event was emitted
        mock_event_store.emit.assert_called()

        # Find the BUSINESS event with type 'created'
        creation_events = [
            call[0][0]
            for call in mock_event_store.emit.call_args_list
            if hasattr(call[0][0], "event_type")
            and "created" in call[0][0].event_type.lower()
        ]

        assert len(creation_events) > 0
        event_data = creation_events[0]
        assert event_data.entity_id == category.id
        assert event_data.entity_type == "CategoricalPattern"


@pytest.mark.performance
class TestCategoricalPerformance:
    """Performance benchmarks for CategoricalPattern operations."""

    @pytest.mark.asyncio
    async def test_bulk_category_creation_performance(self, db):
        """Creating many categories should be performant."""
        import time

        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create many categories
        categories = []
        for i in range(100):
            cat = CategoricalPattern(name=f"Category {i}")
            categories.append(cat)

        # Measure bulk insert time
        start_time = time.time()
        db.add_all(categories)
        await db.commit()
        elapsed_time = time.time() - start_time

        # Verify correctness
        assert len(categories) == 100

        # Performance assertion (should be under 1s for 100 categories)
        assert elapsed_time < 1.0, (
            f"Bulk insert took {elapsed_time:.3f}s, expected < 1.0s"
        )

    @pytest.mark.asyncio
    async def test_slug_uniqueness_validation_performance(self, db):
        """Slug uniqueness validation should be fast even with many existing categories."""
        import time

        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create many existing categories
        for i in range(100):
            cat = CategoricalPattern(name=f"Category {i}", slug=f"category-{i}")
            db.add(cat)
        await db.commit()

        # Create new category and measure validation time
        new_cat = CategoricalPattern(name="New Category", slug="new-category")
        start_time = time.time()
        await new_cat.validate_unique_slug(db)
        elapsed_time = time.time() - start_time

        # Performance assertion (relaxed for CI runners)
        assert elapsed_time < 0.1, (
            f"Validation took {elapsed_time:.3f}s, expected < 0.1s"
        )
