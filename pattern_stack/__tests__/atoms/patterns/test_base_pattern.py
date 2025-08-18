"""Test BasePattern abstract class functionality.

This test suite validates that BasePattern provides the correct
foundation for all pattern types.
"""

import uuid
from datetime import datetime

import pytest
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns import BasePattern, Field
from pattern_stack.testing.patterns import pattern_factory


def unique_table_name(prefix: str) -> str:
    """Generate a unique table name for testing."""
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


@pytest.mark.unit
class TestBasePattern:
    """Test BasePattern functionality."""

    def test_base_pattern_is_abstract(self):
        """BasePattern cannot be instantiated directly."""
        # BasePattern should have __abstract__ = True
        assert hasattr(BasePattern, "__abstract__")
        assert BasePattern.__abstract__ is True

    def test_concrete_pattern_has_core_fields(self):
        """Concrete patterns inherit core fields from BasePattern."""

        concrete_pattern = pattern_factory(
            "ConcreteCoreFieldsPattern",
            __tablename__="test_patterns_core",
            Pattern=type(
                "Pattern",
                (),
                {
                    "entity": "test",
                    "features": ["validation"],
                },
            ),
            name=Field(str, required=True),
        )

        # Check that concrete_pattern has all core fields
        assert hasattr(concrete_pattern, "id")
        assert hasattr(concrete_pattern, "created_at")
        assert hasattr(concrete_pattern, "updated_at")

    def test_concrete_pattern_has_custom_fields(self):
        """Concrete patterns can define custom fields."""

        concrete_pattern = pattern_factory(
            "ConcreteCustomFieldsPattern",
            __tablename__="test_patterns_custom",
            Pattern=type(
                "Pattern",
                (),
                {
                    "entity": "test",
                },
            ),
            name=Field(str, required=True),
            description=mapped_column(String(255), nullable=True),
        )

        assert hasattr(concrete_pattern, "name")
        assert hasattr(concrete_pattern, "description")

    def test_pattern_registration(self):
        """Patterns are registered in the BasePattern registry."""
        # Clear registry first to avoid conflicts
        BasePattern._registry.clear()

        pattern_factory(
            "RegisteredPattern",
            __tablename__="test_patterns_reg",
            Pattern=type(
                "Pattern",
                (),
                {
                    "entity": "test",
                },
            ),
            name=Field(str, required=True),
        )

        # RegisteredPattern should be in the registry
        # Note: The pattern factory appends a unique suffix to the class name
        # So we check if any key starts with "RegisteredPattern"
        registered_keys = [k for k in BasePattern._registry if "RegisteredPattern" in k]
        assert len(registered_keys) > 0, (
            f"Registry contents: {list(BasePattern._registry.keys())}"
        )

    def test_field_processing(self):
        """Field instances are transformed to SQLAlchemy columns."""

        field_pattern = pattern_factory(
            "FieldPattern",
            __tablename__="test_patterns_field",
            Pattern=type(
                "Pattern",
                (),
                {
                    "entity": "test",
                },
            ),
            name=Field(str, required=True),
        )

        # The name field should have been transformed from Field to a column
        assert hasattr(field_pattern, "name")

    def test_pattern_type_property(self):
        """Pattern type property returns correct type name."""

        type_pattern = pattern_factory(
            "TypePattern",
            __tablename__="test_patterns_type",
            Pattern=type(
                "Pattern",
                (),
                {
                    "entity": "test",
                },
            ),
            name=Field(str, required=True),
        )

        instance = type_pattern(name="test")
        assert instance.pattern_type == "type"

    def test_timestamps_initialization(self):
        """Timestamps are initialized on instance creation."""

        timestamp_pattern = pattern_factory(
            "TimestampPattern",
            __tablename__="test_patterns_time",
            Pattern=type(
                "Pattern",
                (),
                {
                    "entity": "test",
                },
            ),
            name=Field(str, required=True),
        )

        instance = timestamp_pattern(name="test")

        # Should have timestamps even though not saved to DB
        assert isinstance(instance.created_at, datetime)
        assert isinstance(instance.updated_at, datetime)
        assert instance.created_at == instance.updated_at

    def test_validate_must_be_implemented(self):
        """Patterns must implement validate() method."""

        class ValidatePattern(BasePattern):
            """Pattern to test validation."""

            __tablename__ = unique_table_name("test_patterns_validate")
            __abstract__ = False

            class Pattern:
                entity = "test"

            name = Field(str, required=True)

            def validate(self) -> None:
                """Implement validation logic."""
                if self.name and len(self.name) > 100:
                    raise ValueError("Name too long")

        # ValidatePattern implements validate
        instance = ValidatePattern(name="test")
        instance.validate()  # Should not raise

        # Test validation logic
        instance.name = "x" * 101
        with pytest.raises(ValueError, match="Name too long"):
            instance.validate()

    def test_repr_format(self):
        """Test string representation of pattern instances."""

        class ReprPattern(BasePattern):
            """Pattern to test repr."""

            __tablename__ = unique_table_name("test_patterns_repr")
            __abstract__ = False

            class Pattern:
                entity = "test"

            name = Field(str, required=True)

            def validate(self) -> None:
                pass

        instance = ReprPattern(name="test")
        repr_str = repr(instance)

        # Should include class name and id
        assert "ReprPattern" in repr_str
        assert "id=" in repr_str

    def test_pattern_config_processing(self):
        """Pattern inner class is processed correctly."""

        class ConfigPattern(BasePattern):
            """Pattern to test Pattern config."""

            __tablename__ = unique_table_name("test_patterns_config")
            __abstract__ = False

            class Pattern:
                entity = "test"
                features = ["validation"]  # noqa: RUF012

            name = Field(str, required=True)

            def validate(self) -> None:
                pass

        assert hasattr(ConfigPattern, "Pattern")
        pattern_config = ConfigPattern.Pattern

        # Check Pattern config attributes
        assert hasattr(pattern_config, "entity")
        assert pattern_config.entity == "test"
        assert hasattr(pattern_config, "features")
        assert "validation" in pattern_config.features


@pytest.mark.unit
class TestBasePatternInheritance:
    """Test that BasePattern works correctly with inheritance."""

    def test_multiple_patterns_separate_registries(self):
        """Multiple pattern types maintain separate registrations."""
        # Clear registry first
        BasePattern._registry.clear()

        class FirstPattern(BasePattern):
            __tablename__ = unique_table_name("first_patterns")
            __abstract__ = False

            class Pattern:
                entity = "first"

            name = Field(str, required=True)

            def validate(self) -> None:
                pass

        class SecondPattern(BasePattern):
            __tablename__ = unique_table_name("second_patterns")
            __abstract__ = False

            class Pattern:
                entity = "second"

            name = Field(str, required=True)

            def validate(self) -> None:
                pass

        # Both should be registered
        assert "FirstPattern" in BasePattern._registry
        assert "SecondPattern" in BasePattern._registry

        # They should be different classes
        assert (
            BasePattern._registry["FirstPattern"]
            is not BasePattern._registry["SecondPattern"]
        )

    def test_abstract_intermediate_pattern(self):
        """Abstract intermediate patterns don't get registered."""
        # Clear registry first
        BasePattern._registry.clear()

        class IntermediatePattern(BasePattern):
            __abstract__ = True

            # Add some intermediate functionality
            status: Mapped[str] = mapped_column(String(50), default="active")

        class FinalPattern(IntermediatePattern):
            __tablename__ = unique_table_name("final_patterns")
            __abstract__ = False

            class Pattern:
                entity = "final"

            name = Field(str, required=True)

            def validate(self) -> None:
                pass

        # IntermediatePattern should NOT be registered (it's abstract)
        assert "IntermediatePattern" not in BasePattern._registry

        # FinalPattern should be registered
        assert "FinalPattern" in BasePattern._registry

        # FinalPattern should have fields from both BasePattern and IntermediatePattern
        assert hasattr(FinalPattern, "id")
        assert hasattr(FinalPattern, "created_at")
        assert hasattr(FinalPattern, "status")
        assert hasattr(FinalPattern, "name")
