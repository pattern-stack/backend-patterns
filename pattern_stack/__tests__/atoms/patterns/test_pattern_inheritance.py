"""Test pattern inheritance and configuration reading.

Tests for BE-62 and BE-63 fixes ensuring:
1. All base patterns are abstract and can't be instantiated directly
2. Pattern configuration is properly read from inherited classes
3. The _get_pattern_config helper method works correctly
"""

from typing import ClassVar

import pytest

from pattern_stack.atoms.patterns import (
    ActorPattern,
    CatalogPattern,
    CategoricalPattern,
    EventPattern,
    RelationalPattern,
)


class TestPatternAbstraction:
    """Test that all base patterns are abstract (BE-62)."""

    def test_actor_pattern_is_abstract(self):
        """ActorPattern should be abstract and not have __tablename__."""
        assert ActorPattern.__abstract__ is True
        assert not hasattr(ActorPattern, "__tablename__")

    def test_catalog_pattern_is_abstract(self):
        """CatalogPattern should be abstract and not have __tablename__."""
        assert CatalogPattern.__abstract__ is True
        assert not hasattr(CatalogPattern, "__tablename__")

    def test_categorical_pattern_is_abstract(self):
        """CategoricalPattern should be abstract and not have __tablename__."""
        assert CategoricalPattern.__abstract__ is True
        assert not hasattr(CategoricalPattern, "__tablename__")

    def test_event_pattern_is_abstract(self):
        """EventPattern should be abstract and not have __tablename__."""
        assert EventPattern.__abstract__ is True
        assert not hasattr(EventPattern, "__tablename__")

    def test_relational_pattern_is_abstract(self):
        """RelationalPattern should be abstract and not have __tablename__."""
        assert RelationalPattern.__abstract__ is True
        assert not hasattr(RelationalPattern, "__tablename__")


class TestPatternInheritance:
    """Test that patterns can be properly inherited without SQLAlchemy errors."""

    def test_actor_pattern_inheritance(self):
        """Test inheriting from ActorPattern with custom configuration."""

        class TestActor(ActorPattern):
            __tablename__ = "inheritance_test_actors"
            __abstract__ = False  # Make it concrete

            class Pattern:
                entity = "test_actor"
                reference_prefix = "TST"

        # Should be able to create the class without errors
        assert TestActor.__tablename__ == "inheritance_test_actors"
        assert hasattr(TestActor, "Pattern")
        assert TestActor.Pattern.reference_prefix == "TST"
        # Verify it's not abstract
        assert TestActor.__abstract__ is False

    def test_catalog_pattern_inheritance(self):
        """Test inheriting from CatalogPattern with custom configuration."""

        class TestProduct(CatalogPattern):
            __tablename__ = "test_products"

            class Pattern:
                entity = "product"
                reference_prefix = "PROD"

        assert TestProduct.__tablename__ == "test_products"
        assert hasattr(TestProduct, "Pattern")
        assert TestProduct.Pattern.reference_prefix == "PROD"

    def test_categorical_pattern_inheritance(self):
        """Test inheriting from CategoricalPattern with custom configuration."""

        class TestCategory(CategoricalPattern):
            __tablename__ = "inheritance_test_categories"

            class Pattern:
                entity = "category"
                reference_prefix = "TCAT"

        assert TestCategory.__tablename__ == "inheritance_test_categories"
        assert hasattr(TestCategory, "Pattern")
        assert TestCategory.Pattern.reference_prefix == "TCAT"

    def test_relational_pattern_inheritance(self):
        """Test inheriting from RelationalPattern with custom configuration."""

        class TestRelation(RelationalPattern):
            __tablename__ = "inheritance_test_relations"

            class Pattern:
                entity = "relation"
                reference_prefix = "TREL"

        assert TestRelation.__tablename__ == "inheritance_test_relations"
        assert hasattr(TestRelation, "Pattern")
        assert TestRelation.Pattern.reference_prefix == "TREL"

    def test_event_pattern_inheritance(self):
        """Test inheriting from EventPattern with custom configuration."""

        class TestEvent(EventPattern):
            __tablename__ = "test_events"

            class Pattern:
                entity = "event"
                reference_prefix = "TEVT"
                states: ClassVar = {
                    "draft": ["submitted"],
                    "submitted": ["approved", "rejected"],
                    "approved": [],
                    "rejected": [],
                }
                initial_state = "draft"

        assert TestEvent.__tablename__ == "test_events"
        assert hasattr(TestEvent, "Pattern")
        assert TestEvent.Pattern.reference_prefix == "TEVT"


class TestPatternConfigurationReading:
    """Test that Pattern configuration is properly read (BE-63)."""

    @pytest.mark.asyncio
    async def test_reference_number_generation_with_custom_prefix(self, async_session):
        """Test that reference numbers use custom prefixes from Pattern config."""

        class CustomActor(ActorPattern):
            __tablename__ = "custom_actors"

            class Pattern:
                entity = "custom_actor"
                reference_prefix = "CUST"

        actor = CustomActor(display_name="Test Actor", actor_type="user")
        ref_num = await actor._generate_reference_number(async_session)

        # Should start with CUST, not ACT
        assert ref_num.startswith("CUST-")
        assert "ACT" not in ref_num

    @pytest.mark.asyncio
    async def test_reference_number_fallback_to_default(self, async_session):
        """Test that reference numbers fall back to defaults when no config."""

        class MinimalActor(ActorPattern):
            __tablename__ = "minimal_actors"
            # No Pattern class defined

        actor = MinimalActor(display_name="Test", actor_type="user")
        ref_num = await actor._generate_reference_number(async_session)

        # Should fall back to ACT default
        assert ref_num.startswith("ACT-")

    def test_get_pattern_config_helper_method(self):
        """Test the _get_pattern_config helper method."""

        class ConfiguredPattern(ActorPattern):
            __tablename__ = "configured_patterns"

            class Pattern:
                entity = "configured"
                reference_prefix = "CFG"
                custom_setting = "test_value"

        instance = ConfiguredPattern(display_name="Test", actor_type="user")

        # Test getting existing config
        assert instance._get_pattern_config("reference_prefix") == "CFG"
        assert instance._get_pattern_config("custom_setting") == "test_value"
        assert instance._get_pattern_config("entity") == "configured"

        # Test default values for missing config
        assert instance._get_pattern_config("missing_key", "default") == "default"
        assert instance._get_pattern_config("missing_key") is None

    @pytest.mark.asyncio
    async def test_multiple_patterns_with_different_configs(self, async_session):
        """Test that multiple inherited patterns maintain separate configs."""

        class ProductCatalog(CatalogPattern):
            __tablename__ = "products"

            class Pattern:
                entity = "product"
                reference_prefix = "PROD"

        class ServiceCatalog(CatalogPattern):
            __tablename__ = "services"

            class Pattern:
                entity = "service"
                reference_prefix = "SERV"

        product = ProductCatalog(name="Test Product", sku="TEST-001", stock_quantity=10)
        service = ServiceCatalog(name="Test Service", sku="SVC-001", stock_quantity=5)

        prod_ref = await product._generate_reference_number(async_session)
        serv_ref = await service._generate_reference_number(async_session)

        assert prod_ref.startswith("PROD-")
        assert serv_ref.startswith("SERV-")


class TestPatternComposition:
    """Test that patterns can be composed together."""

    def test_multiple_pattern_inheritance(self):
        """Test inheriting from multiple patterns simultaneously."""

        class CompositeEntity(CatalogPattern, EventPattern):
            __tablename__ = "composite_entities"

            class Pattern:
                entity = "composite"
                reference_prefix = "COMP"
                states: ClassVar = {
                    "active": ["inactive"],
                    "inactive": ["active"],
                }
                initial_state = "active"

        # Should have features from both patterns
        assert hasattr(CompositeEntity, "stock_quantity")  # From CatalogPattern
        assert hasattr(CompositeEntity, "state")  # From EventPattern

        CompositeEntity(name="Test", sku="TEST-001", stock_quantity=10, state="active")

        # Reference number should use the configured prefix
        # Note: _generate_reference_number is async and requires a session now
        # This would be tested in an async test:
        # ref_num = await instance._generate_reference_number(async_session)
        # assert ref_num.startswith("COMP-")
