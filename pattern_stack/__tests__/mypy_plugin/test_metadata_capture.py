"""Tests for field metadata capture in BasePattern.

These tests verify that __pattern_field_types__ and __pattern_field_info__
are correctly populated during class creation.
"""

from decimal import Decimal
from uuid import UUID

import pytest

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.fields import Field


class SimpleProduct(BasePattern):
    """Simple product for testing metadata capture."""

    __tablename__ = "simple_products"

    name = Field(str, required=True)
    price = Field(Decimal, required=True)
    stock = Field(int, default=0)
    is_active = Field(bool, default=True)


class ProductWithForeignKeyMetadata(BasePattern):
    """Product with foreign key metadata for testing (abstract to avoid table creation)."""

    __tablename__ = "products_with_fk_metadata"
    __abstract__ = True  # Prevent table creation since FK target doesn't exist

    name = Field(str, required=True)
    # Note: This FK points to non-existent table, but we only test metadata capture
    category_id = Field(UUID, foreign_key="categories.id", nullable=True)


class NullableFieldsProduct(BasePattern):
    """Product with various nullable configurations."""

    __tablename__ = "nullable_products"

    name = Field(str, required=True)  # Not nullable
    email = Field(str)  # Nullable by default (required=False)
    phone = Field(str, nullable=True)  # Explicitly nullable
    code = Field(str, required=False, nullable=False)  # Explicit not nullable


@pytest.mark.unit
class TestFieldMetadataCapture:
    """Tests for __pattern_field_types__ metadata capture."""

    def test_field_types_captured(self) -> None:
        """Test that field types are captured in __pattern_field_types__."""
        assert hasattr(SimpleProduct, "__pattern_field_types__")
        types = SimpleProduct.__pattern_field_types__

        assert "name" in types
        assert types["name"] is str

        assert "price" in types
        assert types["price"] is Decimal

        assert "stock" in types
        assert types["stock"] is int

        assert "is_active" in types
        assert types["is_active"] is bool

    def test_field_info_captured(self) -> None:
        """Test that full field info is captured in __pattern_field_info__."""
        assert hasattr(SimpleProduct, "__pattern_field_info__")
        info = SimpleProduct.__pattern_field_info__

        # Check name field
        assert "name" in info
        assert info["name"]["type"] is str
        assert info["name"]["required"] is True
        assert info["name"]["nullable"] is False

        # Check stock field with default
        assert "stock" in info
        assert info["stock"]["type"] is int
        assert info["stock"]["required"] is False
        assert info["stock"]["default"] is not None  # Has default

    def test_foreign_key_captured(self) -> None:
        """Test that foreign key info is captured."""
        info = ProductWithForeignKeyMetadata.__pattern_field_info__

        assert "category_id" in info
        assert info["category_id"]["type"] is UUID
        assert info["category_id"]["foreign_key"] == "categories.id"
        assert info["category_id"]["nullable"] is True

    def test_nullable_configurations(self) -> None:
        """Test various nullable configurations."""
        info = NullableFieldsProduct.__pattern_field_info__

        # required=True implies not nullable
        assert info["name"]["required"] is True
        assert info["name"]["nullable"] is False

        # Default: not required, nullable
        assert info["email"]["required"] is False
        assert info["email"]["nullable"] is True

        # Explicit nullable=True
        assert info["phone"]["nullable"] is True

        # Explicit nullable=False overrides required=False
        assert info["code"]["required"] is False
        assert info["code"]["nullable"] is False


@pytest.mark.unit
class TestFieldMetadataInheritance:
    """Tests for field metadata inheritance."""

    def test_child_inherits_parent_fields(self) -> None:
        """Test that child classes inherit parent field metadata."""

        class ParentPattern(BasePattern):
            __tablename__ = "parent_patterns"
            __abstract__ = True

            parent_field = Field(str, required=True)

        class ChildPattern(ParentPattern):
            __tablename__ = "child_patterns"

            child_field = Field(int, default=0)

        # Child should have both fields
        assert "parent_field" in ChildPattern.__pattern_field_types__
        assert "child_field" in ChildPattern.__pattern_field_types__

        assert ChildPattern.__pattern_field_types__["parent_field"] is str
        assert ChildPattern.__pattern_field_types__["child_field"] is int

    def test_child_can_override_parent_field(self) -> None:
        """Test that child classes can override parent field metadata."""

        class ParentPattern(BasePattern):
            __tablename__ = "parent_patterns2"
            __abstract__ = True

            shared_field = Field(str, required=False)

        class ChildPattern(ParentPattern):
            __tablename__ = "child_patterns2"

            # Override with different config
            shared_field = Field(str, required=True, max_length=100)

        # Child's version should take precedence
        info = ChildPattern.__pattern_field_info__
        assert info["shared_field"]["required"] is True


@pytest.mark.unit
class TestMetadataUsableByPlugin:
    """Tests that metadata is usable by the mypy plugin."""

    def test_metadata_accessible_at_class_level(self) -> None:
        """Test that metadata is accessible as class attributes."""
        # This is how the mypy plugin will access it
        assert SimpleProduct.__pattern_field_types__["name"] is str

    def test_metadata_contains_all_necessary_info(self) -> None:
        """Test that metadata contains everything the plugin needs."""
        info = SimpleProduct.__pattern_field_info__["name"]

        # Plugin needs these for type inference
        assert "type" in info
        assert "required" in info
        assert "nullable" in info
        assert "default" in info

        # Plugin may need these for validation
        assert "unique" in info
        assert "index" in info
        assert "foreign_key" in info
        assert "choices" in info
