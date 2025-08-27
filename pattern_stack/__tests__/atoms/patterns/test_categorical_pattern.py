"""Test suite for CategoricalPattern implementation.

This module implements comprehensive tests for the CategoricalPattern class
using Test-Driven Development (TDD) methodology. Tests are written before
implementation to drive the design.
"""

from unittest.mock import Mock

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from pattern_stack.atoms.events import EventCategory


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

    def test_has_hierarchy_support(self):
        """CategoricalPattern should support parent-child hierarchy."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Hierarchy support
        assert hasattr(CategoricalPattern, "parent_id")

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

    @pytest.mark.asyncio
    async def test_parent_id_self_reference(self, db):
        """Parent_id should support self-referencing for hierarchy."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create parent category
        parent = CategoricalPattern(name="Parent Category")
        db.add(parent)
        await db.commit()

        # Create child category with parent reference
        child = CategoricalPattern(name="Child Category", parent_id=parent.id)
        db.add(child)
        await db.commit()

        # Verify relationship
        assert child.parent_id == parent.id

        # Query to verify foreign key works
        result = await db.execute(
            select(CategoricalPattern).where(CategoricalPattern.parent_id == parent.id)
        )
        children = result.scalars().all()
        assert len(children) == 1
        assert children[0].id == child.id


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
    async def test_circular_reference_prevention(self, db):
        """Should prevent circular references in hierarchy."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create hierarchy: cat1 -> cat2 -> cat3
        cat1 = CategoricalPattern(name="Category 1")
        cat2 = CategoricalPattern(name="Category 2")
        cat3 = CategoricalPattern(name="Category 3")

        db.add_all([cat1, cat2, cat3])
        await db.commit()

        # Set up hierarchy
        cat2.parent_id = cat1.id
        cat3.parent_id = cat2.id
        await db.commit()

        # Try to create circular reference: cat1.parent = cat3
        cat1.parent_id = cat3.id

        # Validation should detect circular reference
        with pytest.raises(ValueError, match="Circular reference detected"):
            await cat1.validate_hierarchy(db)

    @pytest.mark.asyncio
    async def test_unique_slug_within_parent_scope(self, db):
        """Slug should be unique within the same parent scope."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create parent category
        parent = CategoricalPattern(name="Parent", slug="parent")
        db.add(parent)
        await db.commit()

        # Create first child with slug
        child1 = CategoricalPattern(name="Child 1", slug="child", parent_id=parent.id)
        db.add(child1)
        await db.commit()

        # Try to create second child with same slug under same parent
        child2 = CategoricalPattern(name="Child 2", slug="child", parent_id=parent.id)

        # Validation should fail
        with pytest.raises(ValueError, match="Slug must be unique within parent"):
            await child2.validate_unique_slug_in_parent(db)

        # But same slug under different parent should be allowed
        parent2 = CategoricalPattern(name="Parent 2", slug="parent2")
        db.add(parent2)
        await db.commit()

        child3 = CategoricalPattern(name="Child 3", slug="child", parent_id=parent2.id)
        await child3.validate_unique_slug_in_parent(db)  # Should not raise

    def test_reference_number_generation(self):
        """Reference number should be generated with CAT prefix."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        category = CategoricalPattern(name="Test")
        # Reference number is generated in __init__ via BasePattern
        assert category.reference_number.startswith("CAT-")

    def test_validate_method_exists(self):
        """CategoricalPattern should have a validate method."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        category = CategoricalPattern(name="Test")
        assert hasattr(category, "validate")
        assert callable(category.validate)


@pytest.mark.unit
class TestCategoricalHierarchyMethods:
    """Test hierarchy-related methods for CategoricalPattern."""

    @pytest.mark.asyncio
    async def test_get_ancestors_method(self, db):
        """Should retrieve all ancestors in order from closest to root."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create hierarchy: root -> cat1 -> cat2 -> cat3
        root = CategoricalPattern(name="Root")
        cat1 = CategoricalPattern(name="Level 1")
        cat2 = CategoricalPattern(name="Level 2")
        cat3 = CategoricalPattern(name="Level 3")

        db.add_all([root, cat1, cat2, cat3])
        await db.commit()

        # Set up relationships
        cat1.parent_id = root.id
        cat2.parent_id = cat1.id
        cat3.parent_id = cat2.id
        await db.commit()

        # Get ancestors of cat3
        ancestors = await cat3.get_ancestors(db)

        assert len(ancestors) == 3
        assert ancestors[0].id == cat2.id  # Direct parent first
        assert ancestors[1].id == cat1.id
        assert ancestors[2].id == root.id  # Root last

    @pytest.mark.asyncio
    async def test_get_descendants_method(self, db):
        """Should retrieve all descendants of a category."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create hierarchy
        root = CategoricalPattern(name="Root")
        child1 = CategoricalPattern(name="Child 1")
        child2 = CategoricalPattern(name="Child 2")
        grandchild1 = CategoricalPattern(name="Grandchild 1")
        grandchild2 = CategoricalPattern(name="Grandchild 2")

        db.add_all([root, child1, child2, grandchild1, grandchild2])
        await db.commit()

        # Set up relationships
        child1.parent_id = root.id
        child2.parent_id = root.id
        grandchild1.parent_id = child1.id
        grandchild2.parent_id = child1.id
        await db.commit()

        # Get descendants of root
        descendants = await root.get_descendants(db)

        assert len(descendants) == 4
        descendant_ids = {d.id for d in descendants}
        assert child1.id in descendant_ids
        assert child2.id in descendant_ids
        assert grandchild1.id in descendant_ids
        assert grandchild2.id in descendant_ids

    @pytest.mark.asyncio
    async def test_get_siblings_method(self, db):
        """Should retrieve siblings (same parent) of a category."""
        from pattern_stack.atoms.patterns import CategoricalPattern

        # Create parent and children
        parent = CategoricalPattern(name="Parent")
        child1 = CategoricalPattern(name="Child 1")
        child2 = CategoricalPattern(name="Child 2")
        child3 = CategoricalPattern(name="Child 3")
        other_child = CategoricalPattern(name="Other Parent's Child")

        db.add_all([parent, child1, child2, child3, other_child])
        await db.commit()

        # Set up relationships
        child1.parent_id = parent.id
        child2.parent_id = parent.id
        child3.parent_id = parent.id
        # other_child has no parent (or different parent)
        await db.commit()

        # Get siblings of child1
        siblings = await child1.get_siblings(db)

        assert len(siblings) == 2  # child2 and child3, not including self
        sibling_ids = {s.id for s in siblings}
        assert child2.id in sibling_ids
        assert child3.id in sibling_ids
        assert child1.id not in sibling_ids  # Exclude self
        assert other_child.id not in sibling_ids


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
    async def test_deep_hierarchy_query_performance(self, db):
        """Hierarchy queries should be performant even with deep nesting."""
        from pattern_stack.atoms.patterns import CategoricalPattern
        from pattern_stack.testing.performance import (
            assert_performance,
            measure_performance,
        )

        # Create a deep hierarchy (10 levels)
        categories = []
        parent = None
        for i in range(10):
            cat = CategoricalPattern(name=f"Level {i}")
            if parent:
                cat.parent_id = parent.id
            categories.append(cat)
            parent = cat

        db.add_all(categories)
        await db.commit()

        # Measure ancestor retrieval time
        leaf = categories[-1]
        with measure_performance("deep hierarchy ancestor retrieval") as perf:
            ancestors = await leaf.get_ancestors(db)

        # Verify correctness
        assert len(ancestors) == 9  # All except self

        # Performance assertion with adaptive threshold
        assert_performance(
            perf.elapsed_time,
            base_threshold=0.1,  # 100ms base threshold
            operation="Deep hierarchy query (10 levels)",
            warn_only=True,  # Warn instead of fail in CI
        )

    @pytest.mark.asyncio
    async def test_large_sibling_set_performance(self, db):
        """Sibling queries should be performant with many siblings."""
        from pattern_stack.atoms.patterns import CategoricalPattern
        from pattern_stack.testing.performance import (
            assert_performance,
            measure_performance,
        )

        # Create parent with many children
        parent = CategoricalPattern(name="Parent")
        db.add(parent)
        await db.commit()

        # Create 100 children
        children = []
        for i in range(100):
            child = CategoricalPattern(name=f"Child {i}", parent_id=parent.id)
            children.append(child)

        db.add_all(children)
        await db.commit()

        # Measure sibling retrieval time
        first_child = children[0]
        with measure_performance("large sibling set query") as perf:
            siblings = await first_child.get_siblings(db)

        # Verify correctness
        assert len(siblings) == 99  # All except self

        # Performance assertion with adaptive threshold
        assert_performance(
            perf.elapsed_time,
            base_threshold=0.05,  # 50ms base threshold
            operation="Large sibling query (100 siblings)",
            warn_only=True,  # Warn instead of fail in CI
        )
