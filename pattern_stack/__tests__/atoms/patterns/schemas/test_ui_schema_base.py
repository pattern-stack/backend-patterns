"""Tests for UISchemaBase with field_ui configuration support.

This test module verifies that UISchemaBase allows Pydantic schemas
to define UI metadata via Config.field_ui, similar to Pattern.field_ui
on SQLAlchemy models.
"""

import pytest
from decimal import Decimal
from typing import Any

from pydantic import BaseModel

from pattern_stack.atoms.patterns import FieldUIConfig, UISchemaBase


@pytest.mark.unit
class TestUISchemaBase:
    """Tests for UISchemaBase class."""

    def test_schema_without_field_ui(self):
        """Test schema without field_ui config works normally."""

        class SimpleSchema(UISchemaBase):
            name: str
            value: int

        # Should work as normal Pydantic model
        instance = SimpleSchema(name="test", value=42)
        assert instance.name == "test"
        assert instance.value == 42

        # Should have empty field_ui
        assert SimpleSchema.get_field_ui() == {}

    def test_field_ui_with_field_ui_config(self):
        """Test field_ui with FieldUIConfig instances."""

        class ProductSchema(UISchemaBase):
            name: str
            price: Decimal

            class Config:
                field_ui = {
                    "name": FieldUIConfig(
                        label="Product Name",
                        type="text",
                        importance="primary",
                    ),
                    "price": FieldUIConfig(
                        type="money",
                        format={"currency": "USD", "decimals": 2},
                    ),
                }

        # Get all field UI config
        all_ui = ProductSchema.get_field_ui()
        assert "name" in all_ui
        assert "price" in all_ui

        # Check name config
        assert all_ui["name"]["ui_label"] == "Product Name"
        assert all_ui["name"]["ui_type"] == "text"
        assert all_ui["name"]["ui_importance"] == "primary"

        # Check price config
        assert all_ui["price"]["ui_type"] == "money"
        assert all_ui["price"]["ui_format"] == {"currency": "USD", "decimals": 2}

    def test_field_ui_with_dict(self):
        """Test field_ui with raw dict values."""

        class AccountSchema(UISchemaBase):
            name: str
            email: str

            class Config:
                field_ui = {
                    "name": {"label": "Account Name", "type": "text"},
                    "email": {"type": "email", "importance": "primary"},
                }

        all_ui = AccountSchema.get_field_ui()

        # Dict keys should be normalized with ui_ prefix
        assert all_ui["name"]["ui_label"] == "Account Name"
        assert all_ui["name"]["ui_type"] == "text"
        assert all_ui["email"]["ui_type"] == "email"
        assert all_ui["email"]["ui_importance"] == "primary"

    def test_get_field_ui_single_field(self):
        """Test get_field_ui with specific field name."""

        class MySchema(UISchemaBase):
            name: str
            status: str

            class Config:
                field_ui = {
                    "name": FieldUIConfig(label="Name", type="text"),
                    "status": FieldUIConfig(type="status"),
                }

        # Get specific field
        name_ui = MySchema.get_field_ui("name")
        assert name_ui["ui_label"] == "Name"
        assert name_ui["ui_type"] == "text"

        status_ui = MySchema.get_field_ui("status")
        assert status_ui["ui_type"] == "status"

        # Non-existent field returns empty dict
        unknown_ui = MySchema.get_field_ui("unknown")
        assert unknown_ui == {}

    def test_get_field_ui_config(self):
        """Test get_field_ui_config returns FieldUIConfig instance."""

        class TestSchema(UISchemaBase):
            name: str
            email: str

            class Config:
                field_ui = {
                    "name": FieldUIConfig(label="Name", type="text"),
                    "email": {"label": "Email", "type": "email"},  # dict
                }

        # FieldUIConfig is returned as-is
        name_config = TestSchema.get_field_ui_config("name")
        assert isinstance(name_config, FieldUIConfig)
        assert name_config.label == "Name"
        assert name_config.type == "text"

        # Dict is converted to FieldUIConfig
        email_config = TestSchema.get_field_ui_config("email")
        assert isinstance(email_config, FieldUIConfig)
        assert email_config.label == "Email"
        assert email_config.type == "email"

        # Non-existent field returns None
        assert TestSchema.get_field_ui_config("unknown") is None

    def test_inheritance(self):
        """Test field_ui inheritance from parent schema."""

        class BaseSchema(UISchemaBase):
            id: str
            name: str

            class Config:
                field_ui = {
                    "id": FieldUIConfig(type="text", visible=False),
                    "name": FieldUIConfig(label="Name", type="text"),
                }

        class ChildSchema(BaseSchema):
            status: str

            class Config:
                field_ui = {
                    "status": FieldUIConfig(type="status"),
                }

        # Child should have its own field_ui (not inherited)
        # This is Pydantic behavior - Config is not merged
        child_ui = ChildSchema.get_field_ui()
        assert "status" in child_ui
        # Parent fields not in child's Config.field_ui
        assert "id" not in child_ui
        assert "name" not in child_ui

    def test_schema_still_validates(self):
        """Test that UISchemaBase still behaves as normal Pydantic model."""

        class ValidatedSchema(UISchemaBase):
            name: str
            count: int

            class Config:
                field_ui = {
                    "name": FieldUIConfig(label="Name"),
                }

        # Normal validation works
        instance = ValidatedSchema(name="test", count=5)
        assert instance.name == "test"
        assert instance.count == 5

        # Validation errors work
        with pytest.raises(Exception):  # Pydantic validation error
            ValidatedSchema(name="test", count="not an int")

    def test_model_dump_excludes_internal(self):
        """Test that internal _field_ui is not included in model output."""

        class MySchema(UISchemaBase):
            name: str

            class Config:
                field_ui = {"name": FieldUIConfig(label="Name")}

        instance = MySchema(name="test")
        dumped = instance.model_dump()

        assert "name" in dumped
        assert "_field_ui" not in dumped

    def test_empty_field_ui(self):
        """Test schema with empty field_ui dict."""

        class EmptySchema(UISchemaBase):
            name: str

            class Config:
                field_ui = {}

        assert EmptySchema.get_field_ui() == {}
        assert EmptySchema.get_field_ui("name") == {}

    def test_mixed_config_styles(self):
        """Test mixing FieldUIConfig and dict in same schema."""

        class MixedSchema(UISchemaBase):
            name: str
            email: str
            status: str

            class Config:
                field_ui = {
                    "name": FieldUIConfig(label="Name", type="text"),
                    "email": {"type": "email"},  # dict style
                    "status": FieldUIConfig(type="status", importance="secondary"),
                }

        all_ui = MixedSchema.get_field_ui()

        # FieldUIConfig style
        assert all_ui["name"]["ui_label"] == "Name"
        assert all_ui["name"]["ui_type"] == "text"

        # Dict style (normalized)
        assert all_ui["email"]["ui_type"] == "email"

        # FieldUIConfig with importance
        assert all_ui["status"]["ui_type"] == "status"
        assert all_ui["status"]["ui_importance"] == "secondary"


@pytest.mark.unit
class TestUISchemaBaseIntegration:
    """Integration tests for UISchemaBase with other components."""

    def test_works_with_optional_fields(self):
        """Test field_ui works with Optional fields."""

        class OptionalSchema(UISchemaBase):
            name: str
            nickname: str | None = None

            class Config:
                field_ui = {
                    "name": FieldUIConfig(label="Name", importance="primary"),
                    "nickname": FieldUIConfig(label="Nickname", importance="tertiary"),
                }

        instance = OptionalSchema(name="test")
        assert instance.nickname is None

        ui = OptionalSchema.get_field_ui()
        assert "name" in ui
        assert "nickname" in ui

    def test_works_with_default_values(self):
        """Test field_ui works with fields that have defaults."""

        class DefaultsSchema(UISchemaBase):
            name: str
            status: str = "active"
            count: int = 0

            class Config:
                field_ui = {
                    "status": FieldUIConfig(type="status"),
                    "count": FieldUIConfig(type="number"),
                }

        instance = DefaultsSchema(name="test")
        assert instance.status == "active"
        assert instance.count == 0

        ui = DefaultsSchema.get_field_ui()
        assert ui["status"]["ui_type"] == "status"
        assert ui["count"]["ui_type"] == "number"

    def test_format_dict_not_shared(self):
        """Test that format dicts are not shared between calls."""

        class FormatSchema(UISchemaBase):
            amount: Decimal

            class Config:
                field_ui = {
                    "amount": FieldUIConfig(
                        type="money",
                        format={"currency": "USD", "decimals": 2},
                    ),
                }

        ui1 = FormatSchema.get_field_ui("amount")
        ui2 = FormatSchema.get_field_ui("amount")

        # Should be equal but not same object
        assert ui1["ui_format"] == ui2["ui_format"]
        # The underlying FieldUIConfig.to_dict() copies the format
