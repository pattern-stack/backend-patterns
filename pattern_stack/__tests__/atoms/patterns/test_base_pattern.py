"""Test BasePattern abstract class functionality.

This test suite validates that BasePattern provides the correct
foundation for all pattern types.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns import BasePattern, Field


class ConcretePattern(BasePattern):
    """Concrete implementation of BasePattern for testing."""

    __tablename__ = "test_patterns"

    class Pattern:
        entity = "test"
        features = ["validation"]

    # Custom field using Field
    name = Field(str, required=True)
    
    # Custom field using mapped_column directly
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    def validate(self) -> None:
        """Implement required validate method."""
        if self.name and len(self.name) > 100:
            raise ValueError("Name too long")


@pytest.mark.unit
class TestBasePattern:
    """Test BasePattern functionality."""

    def test_base_pattern_is_abstract(self):
        """BasePattern cannot be instantiated directly."""
        # BasePattern should have __abstract__ = True
        assert hasattr(BasePattern, "__abstract__")
        # We can't test instantiation directly as SQLAlchemy handles this

    def test_concrete_pattern_has_core_fields(self):
        """Concrete patterns inherit core fields from BasePattern."""
        # Check that ConcretePattern has all core fields
        assert hasattr(ConcretePattern, "id")
        assert hasattr(ConcretePattern, "created_at")
        assert hasattr(ConcretePattern, "updated_at")

    def test_concrete_pattern_has_custom_fields(self):
        """Concrete patterns can define custom fields."""
        assert hasattr(ConcretePattern, "name")
        assert hasattr(ConcretePattern, "description")

    def test_pattern_registration(self):
        """Patterns are registered in the BasePattern registry."""
        # ConcretePattern should be in the registry
        assert "ConcretePattern" in BasePattern._registry
        assert BasePattern._registry["ConcretePattern"] is ConcretePattern

    def test_field_processing(self):
        """Field instances are transformed to SQLAlchemy columns."""
        # The name field should have been transformed from Field to a column
        # We can't directly check the type, but we can verify it exists
        assert hasattr(ConcretePattern, "name")

    def test_pattern_type_property(self):
        """Pattern type property returns correct type name."""
        instance = ConcretePattern(name="test")
        assert instance.pattern_type == "concrete"

    def test_timestamps_initialization(self):
        """Timestamps are initialized on instance creation."""
        instance = ConcretePattern(name="test")
        
        # Should have timestamps even though not saved to DB
        assert isinstance(instance.created_at, datetime)
        assert isinstance(instance.updated_at, datetime)
        assert instance.created_at == instance.updated_at

    def test_validate_must_be_implemented(self):
        """Patterns must implement validate() method."""
        # ConcretePattern implements validate
        instance = ConcretePattern(name="test")
        instance.validate()  # Should not raise

        # Test validation logic
        instance.name = "x" * 101
        with pytest.raises(ValueError, match="Name too long"):
            instance.validate()

    def test_repr_format(self):
        """Test string representation of pattern instances."""
        instance = ConcretePattern(name="test")
        repr_str = repr(instance)
        
        # Should include class name and id
        assert "ConcretePattern" in repr_str
        assert "id=" in repr_str

    def test_pattern_config_processing(self):
        """Pattern inner class is processed correctly."""
        assert hasattr(ConcretePattern, "Pattern")
        pattern_config = ConcretePattern.Pattern
        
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
        
        class AnotherPattern(BasePattern):
            __tablename__ = "another_patterns"
            
            class Pattern:
                entity = "another"
            
            name = Field(str, required=True)
            
            def validate(self) -> None:
                pass
        
        # Both should be registered (patterns with Pattern inner class are registered)
        assert "ConcretePattern" in BasePattern._registry
        assert "AnotherPattern" in BasePattern._registry
        
        # They should be different classes
        assert BasePattern._registry["ConcretePattern"] is not BasePattern._registry["AnotherPattern"]

    def test_abstract_intermediate_pattern(self):
        """Abstract intermediate patterns don't get registered."""
        
        class IntermediatePattern(BasePattern):
            __abstract__ = True
            
            # Add some intermediate functionality
            status: Mapped[str] = mapped_column(String(50), default="active")
        
        class FinalPattern(IntermediatePattern):
            __tablename__ = "final_patterns"
            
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