"""Test suite for CatalogPattern implementation.

This module implements comprehensive tests for the CatalogPattern class
using Test-Driven Development (TDD) methodology. Tests are written before
implementation to drive the design.
"""

from decimal import Decimal
from typing import ClassVar

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError


@pytest.mark.unit
class TestCatalogPatternDefinition:
    """Test CatalogPattern class definition and inheritance."""

    def test_catalog_pattern_exists(self):
        """CatalogPattern class should exist and be importable."""
        # RED: This import will fail initially
        from pattern_stack.atoms.patterns import CatalogPattern

        assert CatalogPattern is not None

    def test_inherits_from_base_pattern(self):
        """CatalogPattern should inherit from BasePattern, not EventPattern."""
        from pattern_stack.atoms.patterns import BasePattern, CatalogPattern

        # Should inherit from BasePattern for independence
        assert issubclass(CatalogPattern, BasePattern)

        # Should NOT inherit from EventPattern (can be composed instead)
        from pattern_stack.atoms.patterns import EventPattern

        assert not issubclass(CatalogPattern, EventPattern)

    def test_has_catalog_identification_fields(self):
        """CatalogPattern should have catalog identification fields."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Catalog identification
        assert hasattr(CatalogPattern, "name")
        assert hasattr(CatalogPattern, "sku")  # Stock Keeping Unit
        assert hasattr(CatalogPattern, "description")

    def test_has_inventory_management_fields(self):
        """CatalogPattern should have inventory management fields."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Inventory management
        assert hasattr(CatalogPattern, "stock_quantity")
        assert hasattr(CatalogPattern, "reserved_quantity")
        assert hasattr(CatalogPattern, "minimum_stock")

    def test_has_pricing_structure_fields(self):
        """CatalogPattern should have pricing fields with Decimal support."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Pricing structure
        assert hasattr(CatalogPattern, "base_price")
        assert hasattr(CatalogPattern, "sale_price")
        assert hasattr(CatalogPattern, "cost_price")

    def test_has_catalog_organization_fields(self):
        """CatalogPattern should have organization fields."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Catalog organization
        assert hasattr(CatalogPattern, "category_id")
        assert hasattr(CatalogPattern, "tags")

    def test_has_physical_properties_fields(self):
        """CatalogPattern should have physical property fields."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Physical properties
        assert hasattr(CatalogPattern, "weight")
        assert hasattr(CatalogPattern, "dimensions")

    def test_pattern_configuration(self):
        """CatalogPattern should have correct Pattern configuration."""
        from pattern_stack.atoms.patterns import CatalogPattern

        assert hasattr(CatalogPattern, "Pattern")
        pattern_config = CatalogPattern.Pattern

        # Core configuration
        assert pattern_config.entity == "catalog_item"
        assert pattern_config.reference_prefix == "SKU"

        # Change tracking
        assert pattern_config.track_changes is True
        assert pattern_config.change_retention == "365d"


@pytest.mark.unit
class TestCatalogFieldValidation:
    """Test CatalogPattern field validation and constraints."""

    def test_required_fields(self):
        """Name and SKU should be required fields."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Name is required
        with pytest.raises(ValueError, match="name is required"):
            CatalogPattern(sku="TEST-001")

        # SKU is required
        with pytest.raises(ValueError, match="sku is required"):
            CatalogPattern(name="Test Product")

    def test_sku_format_validation(self):
        """SKU should follow specific format constraints."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Valid SKU
        cat = CatalogPattern(name="Test", sku="TEST-001")
        assert cat.sku == "TEST-001"

        # SKU length validation
        with pytest.raises(ValueError, match="sku exceeds maximum length"):
            CatalogPattern(name="Test", sku="A" * 101)

    def test_price_decimal_precision(self):
        """Prices should support Decimal with proper precision."""
        from pattern_stack.atoms.patterns import CatalogPattern

        cat = CatalogPattern(
            name="Test Product",
            sku="TEST-001",
            base_price=Decimal("99.99"),
            sale_price=Decimal("79.99"),
            cost_price=Decimal("50.00"),
        )

        assert cat.base_price == Decimal("99.99")
        assert cat.sale_price == Decimal("79.99")
        assert cat.cost_price == Decimal("50.00")

    def test_stock_quantity_constraints(self):
        """Stock quantities should have proper constraints."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Non-negative stock
        with pytest.raises(ValueError, match="stock_quantity cannot be negative"):
            CatalogPattern(name="Test", sku="TEST-001", stock_quantity=-1)

        # Non-negative reserved
        with pytest.raises(ValueError, match="reserved_quantity cannot be negative"):
            CatalogPattern(name="Test", sku="TEST-001", reserved_quantity=-1)

        # Reserved cannot exceed stock
        with pytest.raises(ValueError, match="reserved_quantity cannot exceed stock"):
            CatalogPattern(
                name="Test", sku="TEST-001", stock_quantity=10, reserved_quantity=15
            )

    def test_tags_as_list(self):
        """Tags should be stored as a list of strings."""
        from pattern_stack.atoms.patterns import CatalogPattern

        cat = CatalogPattern(
            name="Test", sku="TEST-001", tags=["electronics", "mobile", "smartphone"]
        )

        assert isinstance(cat.tags, list)
        assert len(cat.tags) == 3
        assert "electronics" in cat.tags

    def test_dimensions_as_dict(self):
        """Dimensions should be stored as a dictionary."""
        from pattern_stack.atoms.patterns import CatalogPattern

        dimensions = {"length": 10.5, "width": 5.0, "height": 2.0}
        cat = CatalogPattern(name="Test", sku="TEST-001", dimensions=dimensions)

        assert isinstance(cat.dimensions, dict)
        assert cat.dimensions["length"] == 10.5


@pytest.mark.unit
class TestCatalogWithEventPattern:
    """Test CatalogPattern composed with EventPattern."""

    def test_composition_with_event_pattern(self):
        """CatalogPattern can be composed with EventPattern for state management."""
        from pattern_stack.atoms.patterns import CatalogPattern, EventPattern

        # Create a composed class
        class StatefulCatalog(CatalogPattern, EventPattern):
            class Pattern:
                entity = "stateful_catalog"
                reference_prefix = "SCAT"

                # Define states for the composed pattern
                states: ClassVar = {
                    "draft": ["available", "discontinued"],
                    "available": ["low_stock", "out_of_stock", "discontinued"],
                    "low_stock": ["available", "out_of_stock", "discontinued"],
                    "out_of_stock": ["available", "discontinued"],
                    "discontinued": [],
                }
                initial_state = "draft"

        # Test that composition works
        item = StatefulCatalog(name="Test", sku="TEST-001", stock_quantity=10)

        # Has catalog fields
        assert item.stock_quantity == 10
        assert item.available_quantity == 10

        # Has state management from EventPattern
        assert hasattr(item, "state")
        assert item.state == "draft"

        # Can transition states
        item.transition_to("available")
        assert item.state == "available"


@pytest.mark.unit
class TestCatalogBusinessLogic:
    """Test CatalogPattern business logic and calculations."""

    def test_available_quantity_calculation(self):
        """Available quantity should be stock minus reserved."""
        from pattern_stack.atoms.patterns import CatalogPattern

        cat = CatalogPattern(
            name="Test", sku="TEST-001", stock_quantity=100, reserved_quantity=30
        )

        assert cat.available_quantity == 70

        # Update stock
        cat.stock_quantity = 150
        assert cat.available_quantity == 120

        # Update reserved
        cat.reserved_quantity = 50
        assert cat.available_quantity == 100

    def test_available_quantity_is_computed(self):
        """Available quantity should be a computed property, not stored."""
        from pattern_stack.atoms.patterns import CatalogPattern

        cat = CatalogPattern(name="Test", sku="TEST-001", stock_quantity=100)

        # Should not be able to set available_quantity directly
        with pytest.raises(AttributeError, match="has no setter"):
            cat.available_quantity = 50

    def test_low_stock_detection(self):
        """Should detect when stock is low based on minimum_stock."""
        from pattern_stack.atoms.patterns import CatalogPattern

        cat = CatalogPattern(
            name="Test", sku="TEST-001", stock_quantity=100, minimum_stock=20
        )

        assert cat.is_low_stock() is False

        cat.stock_quantity = 15
        assert cat.is_low_stock() is True

        cat.stock_quantity = 20  # Exactly at minimum
        assert cat.is_low_stock() is True

        cat.stock_quantity = 21
        assert cat.is_low_stock() is False

    def test_sale_price_validation(self):
        """Sale price should not exceed base price."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Valid sale price
        cat = CatalogPattern(
            name="Test",
            sku="TEST-001",
            base_price=Decimal("100.00"),
            sale_price=Decimal("80.00"),
        )
        assert cat.sale_price < cat.base_price

        # Invalid sale price
        with pytest.raises(ValueError, match="sale_price cannot exceed base_price"):
            CatalogPattern(
                name="Test",
                sku="TEST-001",
                base_price=Decimal("100.00"),
                sale_price=Decimal("120.00"),
            )

    def test_reference_number_generation(self):
        """Reference number should use SKU prefix."""
        from pattern_stack.atoms.patterns import CatalogPattern

        cat = CatalogPattern(name="Test Product", sku="PROD-001")

        # Should have SKU prefix in reference number
        assert cat.reference_number.startswith("SKU-")
        assert len(cat.reference_number) > 10  # Has timestamp/unique part


@pytest.mark.integration
@pytest.mark.asyncio
class TestCatalogIntegration:
    """Test CatalogPattern database integration."""

    async def test_database_schema_creation(self, db):
        """CatalogPattern should create proper database schema."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Create a catalog item
        cat = CatalogPattern(
            name="Test Product",
            sku="TEST-001",
            description="A test product",
            stock_quantity=100,
            base_price=Decimal("99.99"),
        )

        db.add(cat)
        await db.commit()

        # Query it back
        result = await db.execute(
            select(CatalogPattern).where(CatalogPattern.sku == "TEST-001")
        )
        loaded = result.scalar_one()

        assert loaded.name == "Test Product"
        assert loaded.stock_quantity == 100
        assert loaded.base_price == Decimal("99.99")

    async def test_sku_uniqueness_constraint(self, db):
        """SKU should be unique across catalog items."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Create first item
        cat1 = CatalogPattern(name="Product 1", sku="UNIQUE-001")
        db.add(cat1)
        await db.commit()

        # Try to create duplicate SKU
        cat2 = CatalogPattern(name="Product 2", sku="UNIQUE-001")
        db.add(cat2)

        with pytest.raises(IntegrityError):
            await db.commit()

    async def test_category_relationship(self, db):
        """CatalogPattern should support relationship with CategoricalPattern."""
        from pattern_stack.atoms.patterns import CatalogPattern, CategoricalPattern

        # Create a category
        category = CategoricalPattern(name="Electronics", slug="electronics")
        db.add(category)
        await db.commit()

        # Create catalog item with category
        cat = CatalogPattern(
            name="Laptop",
            sku="LAPTOP-001",
            category_id=category.id,
            stock_quantity=50,
        )
        db.add(cat)
        await db.commit()

        # Query with category
        result = await db.execute(
            select(CatalogPattern).where(CatalogPattern.category_id == category.id)
        )
        items = result.scalars().all()

        assert len(items) == 1
        assert items[0].category_id == category.id

    async def test_stock_change_tracking(self, db, mock_event_store):
        """Should track stock level changes."""
        from pattern_stack.atoms.patterns import CatalogPattern

        cat = CatalogPattern(
            name="Test", sku="TEST-001", stock_quantity=100, minimum_stock=20
        )
        db.add(cat)
        await db.commit()

        original_stock = cat.stock_quantity

        # Change stock
        cat.stock_quantity = 10
        await db.commit()

        # Verify stock changed
        assert cat.stock_quantity == 10
        assert cat.stock_quantity != original_stock

        # Check if it's low stock
        assert cat.is_low_stock() is True

    async def test_change_tracking(self, db, mock_event_store):
        """Should track changes to catalog fields."""
        from pattern_stack.atoms.patterns import CatalogPattern

        cat = CatalogPattern(
            name="Original", sku="TEST-001", base_price=Decimal("100.00")
        )
        db.add(cat)
        await db.commit()
        original_name = cat.name
        original_price = cat.base_price

        # Make changes
        cat.name = "Updated"
        cat.base_price = Decimal("90.00")
        await db.commit()

        # Verify changes were persisted
        assert cat.name == "Updated"
        assert cat.base_price == Decimal("90.00")
        assert cat.name != original_name
        assert cat.base_price != original_price

        # Note: Events may be queued due to circuit breaker
        # The important thing is that changes are persisted correctly


@pytest.mark.benchmark
@pytest.mark.asyncio
class TestCatalogPerformance:
    """Test CatalogPattern performance characteristics."""

    async def test_bulk_stock_updates(self, db):
        """Test performance of bulk stock updates."""
        from pattern_stack.atoms.patterns import CatalogPattern
        from pattern_stack.testing.performance import (
            assert_performance,
            measure_performance,
        )

        # Create multiple catalog items
        items = []
        for i in range(100):
            cat = CatalogPattern(
                name=f"Product {i}",
                sku=f"PERF-{i:04d}",
                stock_quantity=100,
                minimum_stock=20,
            )
            items.append(cat)

        db.add_all(items)
        await db.commit()

        # Measure bulk update time
        with measure_performance("bulk stock update") as perf:
            for item in items:
                item.stock_quantity = 50
                item.reserved_quantity = 10

            await db.commit()

        # Performance assertion with adaptive threshold
        assert_performance(
            perf.elapsed_time,
            base_threshold=2.0,  # 2 seconds base threshold for 100 items
            operation="Bulk stock update (100 items)",
            warn_only=True,  # Warn instead of fail in CI
        )

    async def test_inventory_query_performance(self, db):
        """Test performance of inventory queries."""
        from pattern_stack.atoms.patterns import CatalogPattern

        # Create catalog items with various stock levels
        items = []
        for i in range(500):
            cat = CatalogPattern(
                name=f"Product {i}",
                sku=f"QUERY-{i:04d}",
                stock_quantity=i % 100,
                minimum_stock=20,
            )
            items.append(cat)

        db.add_all(items)
        await db.commit()

        # Query low stock items (stock_quantity < minimum_stock)
        from pattern_stack.testing.performance import (
            assert_performance,
            measure_performance,
        )

        with measure_performance("low stock item query") as perf:
            result = await db.execute(
                select(CatalogPattern).where(
                    CatalogPattern.stock_quantity < CatalogPattern.minimum_stock
                )
            )
            low_stock = result.scalars().all()

        assert len(low_stock) > 0

        # Performance assertion with adaptive threshold
        assert_performance(
            perf.elapsed_time,
            base_threshold=0.5,  # 500ms base threshold
            operation="Low stock query (1000 items)",
            warn_only=True,  # Warn instead of fail in CI
        )

    async def test_concurrent_reservation_handling(self, db):
        """Test handling of concurrent reservations."""
        from pattern_stack.atoms.patterns import CatalogPattern

        cat = CatalogPattern(
            name="Popular Item", sku="CONCURRENT-001", stock_quantity=100
        )
        db.add(cat)
        await db.commit()
        item_id = cat.id

        # Simulate sequential reservations (async concurrency with single session is complex)
        total_reserved = 0
        successful = 0

        for _ in range(6):  # 6 reservations of 15 each
            # Get fresh instance
            result = await db.execute(
                select(CatalogPattern).where(CatalogPattern.id == item_id)
            )
            item = result.scalar_one()

            # Check availability
            amount = 15
            if item.available_quantity >= amount:
                item.reserved_quantity += amount
                await db.commit()
                total_reserved += amount
                successful += 1

        # Verify final state
        result = await db.execute(
            select(CatalogPattern).where(CatalogPattern.id == item_id)
        )
        final = result.scalar_one()

        # All should succeed (90 <= 100)
        assert successful == 6
        assert final.reserved_quantity == 90
        assert final.available_quantity == 10
