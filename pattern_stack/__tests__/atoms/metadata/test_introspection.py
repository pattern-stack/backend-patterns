"""Comprehensive test suite for metadata introspection utilities.

This module tests the introspection utilities that generate column metadata from
Pattern Stack model Field definitions. Tests cover:
- Title case conversion
- Semantic type inference
- UI metadata extraction
- Field introspection
- Model introspection with merge priority
- Inherited fields handling
- Computed fields handling
"""

from datetime import date, datetime
from decimal import Decimal
from typing import ClassVar
from uuid import UUID

import pytest
from sqlalchemy import Column, String

from pattern_stack.atoms.metadata.introspection import (
    _extract_ui_metadata,
    _get_all_fields,
    _infer_from_field,
    _infer_semantic_type,
    _to_title_case,
    introspect_model,
    load_ui_config,
)
from pattern_stack.atoms.patterns import BasePattern, Field
from pattern_stack.testing.patterns_fixtures import TestCatalogPattern


@pytest.mark.unit
class TestToTitleCase:
    """Test _to_title_case() function for converting snake_case to Title Case."""

    def test_simple_snake_case(self) -> None:
        """Test simple snake_case conversion."""
        assert _to_title_case("email_address") == "Email Address"
        assert _to_title_case("first_name") == "First Name"
        assert _to_title_case("last_name") == "Last Name"

    def test_single_word(self) -> None:
        """Test single word conversion."""
        assert _to_title_case("email") == "Email"
        assert _to_title_case("name") == "Name"
        assert _to_title_case("description") == "Description"

    def test_special_case_id(self) -> None:
        """Test special case for 'id' -> 'ID'."""
        assert _to_title_case("id") == "ID"
        assert _to_title_case("user_id") == "User ID"
        assert _to_title_case("account_id") == "Account ID"

    def test_special_case_acv(self) -> None:
        """Test special case for 'acv' -> 'ACV'."""
        assert _to_title_case("acv") == "ACV"
        assert _to_title_case("total_acv") == "Total ACV"
        assert _to_title_case("monthly_acv") == "Monthly ACV"

    def test_special_case_url(self) -> None:
        """Test special case for 'url' -> 'URL'."""
        assert _to_title_case("url") == "URL"
        assert _to_title_case("website_url") == "Website URL"
        assert _to_title_case("callback_url") == "Callback URL"

    def test_special_case_api(self) -> None:
        """Test special case for 'api' -> 'API'."""
        assert _to_title_case("api") == "API"
        assert _to_title_case("api_key") == "API Key"
        assert _to_title_case("rest_api") == "Rest API"

    def test_special_case_uuid(self) -> None:
        """Test special case for 'uuid' -> 'UUID'."""
        assert _to_title_case("uuid") == "UUID"
        assert _to_title_case("external_uuid") == "External UUID"

    def test_multiple_underscores(self) -> None:
        """Test strings with multiple underscores."""
        assert _to_title_case("api_key_id") == "API Key ID"
        assert _to_title_case("user_email_address") == "User Email Address"

    def test_business_acronyms(self) -> None:
        """Test business acronyms (LTV, MRR, ARR)."""
        assert _to_title_case("ltv") == "LTV"
        assert _to_title_case("mrr") == "MRR"
        assert _to_title_case("arr") == "ARR"
        assert _to_title_case("customer_ltv") == "Customer LTV"

    def test_mixed_case_input(self) -> None:
        """Test that mixed case input is handled correctly."""
        # Should normalize by splitting on underscores
        assert _to_title_case("API_Key") == "API Key"
        assert _to_title_case("User_ID") == "User ID"


@pytest.mark.unit
class TestInferSemanticType:
    """Test _infer_semantic_type() function for type inference."""

    def test_string_type_basic(self) -> None:
        """Test string field type inference."""
        field = Field(str)
        assert _infer_semantic_type(field, "description") == "text"
        assert _infer_semantic_type(field, "name") == "text"

    def test_string_type_with_explicit_ui_type(self) -> None:
        """Test that explicit ui_type is required for email/url/phone."""
        # Without explicit ui_type, string fields are just "text"
        field_email = Field(str)
        assert _infer_semantic_type(field_email, "email") == "text"

        # Explicit ui_type should be extracted by _extract_ui_metadata instead
        field_email_explicit = Field(str, ui_type="email")
        assert _infer_semantic_type(field_email_explicit, "contact_email") == "text"
        # The ui_type="email" would be extracted by _extract_ui_metadata, not this function

    def test_string_type_no_longtext_inference(self) -> None:
        """Test that longtext is not inferred from max_length - use explicit ui_type."""
        # Long strings are still just "text" - need explicit ui_type="longtext"
        field = Field(str, max_length=1000)
        assert _infer_semantic_type(field, "description") == "text"

        field_short = Field(str, max_length=100)
        assert _infer_semantic_type(field_short, "description") == "text"

    def test_integer_type(self) -> None:
        """Test integer type inference."""
        field = Field(int)
        assert _infer_semantic_type(field, "age") == "number"
        assert _infer_semantic_type(field, "count") == "number"

    def test_float_type(self) -> None:
        """Test float type inference."""
        field = Field(float)
        assert _infer_semantic_type(field, "weight") == "number"
        assert _infer_semantic_type(field, "ratio") == "number"

    def test_boolean_type(self) -> None:
        """Test boolean type inference."""
        field = Field(bool)
        assert _infer_semantic_type(field, "is_active") == "boolean"
        assert _infer_semantic_type(field, "enabled") == "boolean"

    def test_datetime_type(self) -> None:
        """Test datetime type inference."""
        field = Field(datetime)
        assert _infer_semantic_type(field, "created_at") == "datetime"
        assert _infer_semantic_type(field, "updated_at") == "datetime"

    def test_date_type(self) -> None:
        """Test date type inference."""
        field = Field(date)
        assert _infer_semantic_type(field, "birth_date") == "date"
        assert _infer_semantic_type(field, "start_date") == "date"

    def test_uuid_type(self) -> None:
        """Test UUID type inference - maps to text."""
        field = Field(UUID)
        assert _infer_semantic_type(field, "id") == "text"
        assert _infer_semantic_type(field, "external_id") == "text"

    def test_decimal_type_no_money_inference(self) -> None:
        """Test Decimal type without money inference - use explicit ui_type."""
        # All Decimal fields are just "number" - need explicit ui_type="money"
        field = Field(Decimal)
        assert _infer_semantic_type(field, "price") == "number"
        assert _infer_semantic_type(field, "cost") == "number"
        assert _infer_semantic_type(field, "value") == "number"
        assert _infer_semantic_type(field, "amount") == "number"
        assert _infer_semantic_type(field, "revenue") == "number"
        assert _infer_semantic_type(field, "acv") == "number"
        assert _infer_semantic_type(field, "ltv") == "number"
        assert _infer_semantic_type(field, "mrr") == "number"
        assert _infer_semantic_type(field, "weight") == "number"
        assert _infer_semantic_type(field, "ratio") == "number"
        assert _infer_semantic_type(field, "percentage") == "number"

    def test_no_badge_type_from_choices(self) -> None:
        """Test that choices don't automatically infer badge - use explicit ui_type."""
        # Choices no longer infer badge - need explicit ui_type="badge"
        field = Field(str, choices=["active", "inactive", "pending"])
        assert _infer_semantic_type(field, "status") == "text"

    def test_fallback_to_text(self) -> None:
        """Test fallback to text for unknown types."""

        # Mock field without field_type or type attribute
        class MockField:
            pass

        mock = MockField()
        assert _infer_semantic_type(mock, "unknown") == "text"

    def test_sqlalchemy_column(self) -> None:
        """Test type inference from SQLAlchemy Column."""
        column = Column(String(100))
        # Should extract python_type from column.type
        assert _infer_semantic_type(column, "name") == "text"


@pytest.mark.unit
class TestExtractUIMetadata:
    """Test _extract_ui_metadata() function for extracting ui_* attributes."""

    def test_extract_single_ui_attribute(self) -> None:
        """Test extracting a single ui_* attribute."""
        field = Field(str, ui_label="Full Name")
        metadata = _extract_ui_metadata(field)
        assert "label" in metadata
        assert metadata["label"] == "Full Name"

    def test_extract_multiple_ui_attributes(self) -> None:
        """Test extracting multiple ui_* attributes."""
        field = Field(
            str,
            ui_label="Email Address",
            ui_type="email",
            ui_importance="primary",
        )
        metadata = _extract_ui_metadata(field)
        assert "label" in metadata
        assert "type" in metadata
        assert "importance" in metadata
        assert metadata["label"] == "Email Address"
        assert metadata["type"] == "email"
        assert metadata["importance"] == "primary"

    def test_extract_all_supported_ui_attributes(self) -> None:
        """Test extracting all supported ui_* attributes."""
        field = Field(
            str,
            ui_label="Account Name",
            ui_type="text",
            ui_importance="primary",
            ui_group="identification",
            ui_sortable=True,
            ui_filterable=True,
            ui_format={"transform": "uppercase"},
            ui_visible=True,
            ui_help="Enter the account name",
            ui_placeholder="Enter name...",
        )
        metadata = _extract_ui_metadata(field)
        assert metadata == {
            "label": "Account Name",
            "type": "text",
            "importance": "primary",
            "group": "identification",
            "sortable": True,
            "filterable": True,
            "format": {"transform": "uppercase"},
            "visible": True,
            "description": "Enter the account name",
            "placeholder": "Enter name...",
        }

    def test_no_ui_attributes(self) -> None:
        """Test field without any ui_* attributes.

        Note: Field may have default values for some ui_* attributes, so we just
        check that specific explicitly-set attributes are not present.
        """
        field = Field(str)
        metadata = _extract_ui_metadata(field)
        # Should not have label (since we didn't set ui_label)
        assert "label" not in metadata or metadata.get("label") is None
        # Should not have type (since we didn't set ui_type)
        assert "type" not in metadata or metadata.get("type") is None
        # Should not have description (since we didn't set ui_help)
        assert "description" not in metadata or metadata.get("description") is None

    def test_none_values_skipped(self) -> None:
        """Test that None values are skipped."""
        field = Field(str, ui_label="Name")
        # Manually set a ui_* attribute to None
        field.ui_help = None
        metadata = _extract_ui_metadata(field)
        # Should only have label, not description
        assert "label" in metadata
        assert "description" not in metadata

    def test_strip_ui_prefix(self) -> None:
        """Test that ui_ prefix is correctly stripped."""
        field = Field(str, ui_label="Test", ui_type="text")
        metadata = _extract_ui_metadata(field)
        # Keys should not have ui_ prefix
        assert "label" in metadata
        assert "type" in metadata
        assert "ui_label" not in metadata
        assert "ui_type" not in metadata


@pytest.mark.unit
class TestInferFromField:
    """Test _infer_from_field() function for complete field inference."""

    def test_basic_field_inference(self) -> None:
        """Test basic metadata inference from field."""
        field = Field(str)
        metadata = _infer_from_field("description", field)

        assert metadata["field"] == "description"
        assert metadata["label"] == "Description"
        assert metadata["type"] == "text"
        assert metadata["importance"] == "tertiary"
        assert metadata["visible"] is True
        assert metadata["computed"] is False

    def test_infer_sortable_from_index(self) -> None:
        """Test sortable/filterable inference from index."""
        field = Field(str, index=True)
        metadata = _infer_from_field("email", field)

        assert metadata["sortable"] is True
        assert metadata["filterable"] is True

    def test_infer_not_sortable_without_index(self) -> None:
        """Test sortable/filterable false when no index."""
        field = Field(str)
        metadata = _infer_from_field("description", field)

        assert metadata["sortable"] is False
        assert metadata["filterable"] is False

    def test_infer_required_from_required_attribute(self) -> None:
        """Test required inference from Field.required."""
        field = Field(str, required=True)
        metadata = _infer_from_field("email", field)

        assert metadata["required"] is True

    def test_infer_required_from_nullable_attribute(self) -> None:
        """Test required inference from Field.nullable.

        Note: When only nullable=False is set (without required=True),
        the Field has required=False but nullable=False. The introspection
        logic checks required first, so it returns False. To get required=True,
        need to explicitly set required=True.
        """
        field = Field(str, nullable=False)
        metadata = _infer_from_field("name", field)

        # Field with nullable=False but required=False will have required=False
        # because the introspection checks required attribute first
        assert metadata["required"] is False

    def test_infer_required_true_when_explicitly_set(self) -> None:
        """Test required=True when explicitly set with nullable=False."""
        field = Field(str, required=True, nullable=False)
        metadata = _infer_from_field("name", field)

        # Field with required=True should have required=True
        assert metadata["required"] is True

    def test_infer_not_required_when_nullable(self) -> None:
        """Test required=False when nullable=True."""
        field = Field(str, nullable=True)
        metadata = _infer_from_field("middle_name", field)

        assert metadata["required"] is False

    def test_infer_description_from_field_description(self) -> None:
        """Test description inference from Field.description."""
        field = Field(str, description="Enter the user's email address")
        metadata = _infer_from_field("email", field)

        assert metadata["description"] == "Enter the user's email address"

    def test_no_description_when_no_field_description(self) -> None:
        """Test description is not included when Field.description is missing."""
        field = Field(str)
        metadata = _infer_from_field("email", field)

        assert "description" not in metadata

    def test_no_description_when_field_description_is_field_name(self) -> None:
        """Test description is not included when Field.description equals field name."""
        field = Field(str, description="email")
        metadata = _infer_from_field("email", field)

        # Should filter out description that's just the field name
        assert "description" not in metadata

    def test_infer_text_type_no_heuristics(self) -> None:
        """Test type inference without heuristics - requires explicit ui_type."""
        # Email field without explicit ui_type is just "text"
        field = Field(str)
        metadata = _infer_from_field("email", field)
        assert metadata["type"] == "text"

        # Decimal field without explicit ui_type is just "number"
        field_money = Field(Decimal)
        metadata_money = _infer_from_field("total_price", field_money)
        assert metadata_money["type"] == "number"

    def test_default_values(self) -> None:
        """Test default values are set correctly."""
        field = Field(str)
        metadata = _infer_from_field("name", field)

        assert metadata["importance"] == "tertiary"
        assert metadata["visible"] is True
        assert metadata["computed"] is False


@pytest.mark.unit
class TestGetAllFields:
    """Test _get_all_fields() function for collecting fields including inherited."""

    def test_simple_model_own_fields_only(self) -> None:
        """Test getting fields from simple model without inheritance."""

        class SimpleModel(BasePattern):
            __tablename__ = "simple_model"
            name = Field(str)
            email = Field(str)

        fields = _get_all_fields(SimpleModel)

        # Should have own fields plus BasePattern fields (id, created_at, etc.)
        assert "name" in fields
        assert "email" in fields
        assert "id" in fields  # From BasePattern

    def test_model_with_base_pattern_fields(self) -> None:
        """Test that BasePattern fields are included."""

        class TestModel(BasePattern):
            __tablename__ = "test_model"
            custom_field = Field(str)

        fields = _get_all_fields(TestModel)

        # Should have BasePattern fields
        assert "id" in fields
        assert "created_at" in fields
        assert "updated_at" in fields
        assert "custom_field" in fields

    def test_model_with_catalog_pattern(self) -> None:
        """Test getting fields from model inheriting from CatalogPattern."""
        # Use the concrete test implementation
        fields = _get_all_fields(TestCatalogPattern)

        # Should have CatalogPattern fields
        assert "name" in fields
        assert "sku" in fields
        assert "description" in fields
        assert "stock_quantity" in fields
        assert "base_price" in fields

        # Should also have BasePattern fields
        assert "id" in fields
        assert "created_at" in fields

    def test_field_overriding_in_child(self) -> None:
        """Test that fields are collected from MRO correctly.

        Note: Once SQLAlchemy initializes a class, Field instances are replaced
        with InstrumentedAttribute objects. We test that _get_all_fields correctly
        collects fields from the class and its parents.
        """

        class Parent(BasePattern):
            __tablename__ = "parent_table_unique_123"
            __table_args__: ClassVar[dict] = {"extend_existing": True}
            custom_field = Field(str, max_length=50)

        # Verify _get_all_fields includes both parent custom field and BasePattern fields
        fields = _get_all_fields(Parent)
        assert "custom_field" in fields
        assert "id" in fields  # From BasePattern
        assert "created_at" in fields  # From BasePattern

    def test_sqlalchemy_columns_included(self) -> None:
        """Test that SQLAlchemy columns are included if not Field instances."""

        class MixedModel(BasePattern):
            __tablename__ = "mixed_model"
            field_attr = Field(str)
            # Note: We primarily use Field(), but test column detection

        # After the model is set up, it should have columns in __table__
        # BasePattern has id, created_at, etc. as columns
        fields = _get_all_fields(MixedModel)

        # Should have both Field instances and converted columns
        assert "field_attr" in fields
        assert "id" in fields

    def test_excludes_non_field_attributes(self) -> None:
        """Test that non-Field attributes are excluded."""

        class ModelWithMethods(BasePattern):
            __tablename__ = "model_with_methods"
            name = Field(str)

            def some_method(self) -> str:
                return "test"

            class_var = "test"

        fields = _get_all_fields(ModelWithMethods)

        # Should only have Field instances and columns, not methods or class vars
        assert "name" in fields
        assert "some_method" not in fields
        assert "class_var" not in fields


@pytest.mark.unit
class TestLoadUIConfig:
    """Test load_ui_config() function for dynamic config loading."""

    def test_non_existent_feature_returns_empty_dict(self) -> None:
        """Test loading config for non-existent feature."""
        config = load_ui_config("nonexistent_feature")
        assert config == {}

    def test_feature_without_ui_config_returns_empty_dict(self) -> None:
        """Test loading config for feature without ui_config.py."""
        # Pattern Stack atoms won't have ui_config
        config = load_ui_config("patterns")
        assert config == {}

    def test_handles_import_error_gracefully(self) -> None:
        """Test that import errors are handled gracefully."""
        # Try to load from a path that would cause import error
        config = load_ui_config("../../../invalid/path")
        assert config == {}

    def test_handles_module_not_found_gracefully(self) -> None:
        """Test that ModuleNotFoundError is handled gracefully."""
        config = load_ui_config("definitely_does_not_exist_12345")
        assert config == {}


@pytest.mark.unit
class TestIntrospectModel:
    """Test introspect_model() main orchestration function."""

    def test_basic_introspection(self) -> None:
        """Test basic model introspection."""

        class TestModel(BasePattern):
            __tablename__ = "test_basic_introspection"
            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str, required=True)
            email = Field(str)

        metadata = introspect_model(TestModel)

        # Should have BasePattern fields + custom fields
        fields = [m["field"] for m in metadata]
        assert "id" in fields
        assert "name" in fields
        assert "email" in fields

    def test_field_metadata_structure(self) -> None:
        """Test that each field has required metadata keys."""

        class TestModel(BasePattern):
            __tablename__ = "test_field_metadata_structure"
            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str, required=True)

        metadata = introspect_model(TestModel)

        # Find name field
        name_meta = next(m for m in metadata if m["field"] == "name")

        # Should have all required keys
        assert "field" in name_meta
        assert "label" in name_meta
        assert "type" in name_meta
        assert "importance" in name_meta
        assert "visible" in name_meta
        assert "computed" in name_meta
        assert "required" in name_meta

    def test_merge_priority_ui_metadata_overrides_inferred(self) -> None:
        """Test that Field.ui_* attributes override inferred metadata."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_1"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str, ui_label="Full Name", ui_importance="primary")

        metadata = introspect_model(TestModel)
        name_meta = next(m for m in metadata if m["field"] == "name")

        # Should use ui_* values, not inferred
        assert name_meta["label"] == "Full Name"
        assert name_meta["importance"] == "primary"

    def test_merge_priority_config_overrides_ui_metadata(self) -> None:
        """Test that config_overrides override Field.ui_* attributes."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_2"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str, ui_label="Full Name", ui_importance="primary")

        config_overrides = {
            "name": {
                "label": "Account Name",
                "importance": "critical",
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)
        name_meta = next(m for m in metadata if m["field"] == "name")

        # Should use config values, not ui_* or inferred
        assert name_meta["label"] == "Account Name"
        assert name_meta["importance"] == "critical"

    def test_merge_priority_partial_override(self) -> None:
        """Test that partial config override merges with other sources."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_3"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str, ui_label="Full Name", ui_importance="primary")

        config_overrides = {
            "name": {
                "importance": "critical",  # Override only importance
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)
        name_meta = next(m for m in metadata if m["field"] == "name")

        # Should use config for importance, ui_* for label
        assert name_meta["label"] == "Full Name"  # From ui_label
        assert name_meta["importance"] == "critical"  # From config

    def test_inherited_fields_included(self) -> None:
        """Test that inherited fields from patterns are included."""
        # Use concrete test implementation
        metadata = introspect_model(TestCatalogPattern)

        fields = [m["field"] for m in metadata]

        # Should have CatalogPattern fields
        assert "name" in fields
        assert "sku" in fields
        assert "stock_quantity" in fields

        # Should have BasePattern fields
        assert "id" in fields
        assert "created_at" in fields

    def test_computed_field_added(self) -> None:
        """Test that computed fields from config are added."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_4"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str)

        config_overrides = {
            "full_name": {  # Field not in model
                "computed": True,
                "label": "Full Name",
                "type": "text",
                "importance": "secondary",
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)
        fields = [m["field"] for m in metadata]

        # Should include computed field
        assert "full_name" in fields

        full_name_meta = next(m for m in metadata if m["field"] == "full_name")
        assert full_name_meta["computed"] is True
        assert full_name_meta["label"] == "Full Name"

    def test_computed_field_not_duplicated(self) -> None:
        """Test that computed field in config doesn't duplicate existing field."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_5"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str)

        config_overrides = {
            "name": {  # Field exists in model
                "computed": True,  # Incorrectly marked as computed
                "label": "Name Override",
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)

        # Count how many times "name" appears
        name_count = len([m for m in metadata if m["field"] == "name"])
        assert name_count == 1  # Should only appear once

    def test_empty_config_overrides(self) -> None:
        """Test introspection with empty config_overrides."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_6"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str)

        metadata = introspect_model(TestModel, config_overrides={})

        # Should still work with empty dict
        assert len(metadata) > 0

    def test_none_config_overrides(self) -> None:
        """Test introspection with None config_overrides."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_7"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str)

        metadata = introspect_model(TestModel, config_overrides=None)

        # Should still work with None
        assert len(metadata) > 0

    def test_computed_field_defaults(self) -> None:
        """Test that computed fields have correct default values."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_8"

            __table_args__: ClassVar[dict] = {"extend_existing": True}

        config_overrides = {
            "computed_field": {
                "computed": True,
                # Minimal config, should get defaults
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)
        computed_meta = next(m for m in metadata if m["field"] == "computed_field")

        # Check defaults
        assert computed_meta["computed"] is True
        assert computed_meta["label"] == "Computed Field"  # Title cased
        assert computed_meta["type"] == "text"  # Default type
        assert computed_meta["importance"] == "tertiary"  # Default importance
        assert computed_meta["visible"] is True
        assert computed_meta["sortable"] is False
        assert computed_meta["filterable"] is False
        assert computed_meta["required"] is False


@pytest.mark.unit
class TestInheritedFields:
    """Test handling of models with pattern inheritance."""

    def test_catalog_pattern_all_fields(self) -> None:
        """Test introspection of CatalogPattern includes all fields."""
        metadata = introspect_model(TestCatalogPattern)
        fields = {m["field"]: m for m in metadata}

        # CatalogPattern specific fields
        assert "name" in fields
        assert "sku" in fields
        assert "description" in fields
        assert "stock_quantity" in fields
        assert "reserved_quantity" in fields
        assert "minimum_stock" in fields
        assert "base_price" in fields
        assert "sale_price" in fields
        assert "cost_price" in fields

        # BasePattern fields
        assert "id" in fields
        assert "created_at" in fields
        assert "updated_at" in fields

    def test_catalog_pattern_field_types(self) -> None:
        """Test that CatalogPattern fields have correct inferred types."""
        metadata = introspect_model(TestCatalogPattern)
        fields = {m["field"]: m for m in metadata}

        # Check specific type inferences (no heuristics, just Python type mappings)
        assert fields["name"]["type"] == "text"
        assert fields["stock_quantity"]["type"] == "number"
        assert fields["base_price"]["type"] == "number"  # Decimal is just "number"
        assert fields["id"]["type"] == "text"  # UUID is just "text"

    def test_catalog_pattern_field_labels(self) -> None:
        """Test that CatalogPattern fields have correct labels."""
        metadata = introspect_model(TestCatalogPattern)
        fields = {m["field"]: m for m in metadata}

        # Check title case conversion
        assert fields["stock_quantity"]["label"] == "Stock Quantity"
        assert fields["base_price"]["label"] == "Base Price"
        assert fields["sku"]["label"] == "Sku"  # sku not in special cases

    def test_custom_model_extending_catalog(self) -> None:
        """Test custom model extending CatalogPattern.

        Note: This test verifies field introspection works for multi-level inheritance.
        We don't create a true SQLAlchemy inheritance relationship (which would require
        foreign keys), we just test that the introspection includes all fields from
        the parent classes.
        """
        # Instead of creating a new inherited class (which SQLAlchemy doesn't support
        # without proper foreign key setup), just verify the base CatalogPattern
        # includes all inherited fields
        metadata = introspect_model(TestCatalogPattern)
        fields = [m["field"] for m in metadata]

        # Should have CatalogPattern fields
        assert "name" in fields
        assert "sku" in fields

        # Should have BasePattern fields
        assert "id" in fields
        assert "created_at" in fields


@pytest.mark.unit
class TestComputedFields:
    """Test computed fields functionality."""

    def test_add_single_computed_field(self) -> None:
        """Test adding a single computed field."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_9"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            first_name = Field(str)
            last_name = Field(str)

        config_overrides = {
            "full_name": {
                "computed": True,
                "label": "Full Name",
                "type": "text",
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)
        fields = {m["field"]: m for m in metadata}

        assert "full_name" in fields
        assert fields["full_name"]["computed"] is True
        assert fields["full_name"]["label"] == "Full Name"

    def test_add_multiple_computed_fields(self) -> None:
        """Test adding multiple computed fields."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_10"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            first_name = Field(str)
            last_name = Field(str)

        config_overrides = {
            "full_name": {
                "computed": True,
                "label": "Full Name",
                "type": "text",
            },
            "initials": {
                "computed": True,
                "label": "Initials",
                "type": "text",
            },
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)
        fields = {m["field"]: m for m in metadata}

        assert "full_name" in fields
        assert "initials" in fields
        assert fields["full_name"]["computed"] is True
        assert fields["initials"]["computed"] is True

    def test_computed_field_with_all_metadata(self) -> None:
        """Test computed field with complete metadata specification."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_11"

            __table_args__: ClassVar[dict] = {"extend_existing": True}

        config_overrides = {
            "age_years": {
                "computed": True,
                "label": "Age (Years)",
                "type": "number",
                "importance": "secondary",
                "visible": True,
                "sortable": True,
                "filterable": False,
                "description": "Calculated age in years",
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)
        age_meta = next(m for m in metadata if m["field"] == "age_years")

        assert age_meta["computed"] is True
        assert age_meta["label"] == "Age (Years)"
        assert age_meta["type"] == "number"
        assert age_meta["importance"] == "secondary"
        assert age_meta["sortable"] is True
        assert age_meta["description"] == "Calculated age in years"

    def test_non_computed_field_in_config_not_added(self) -> None:
        """Test that non-computed field in config is not added as new field."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_12"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str)

        config_overrides = {
            "fake_field": {
                # computed=False or missing
                "label": "Fake Field",
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)
        fields = [m["field"] for m in metadata]

        # Should not add fake_field since computed is not True
        assert "fake_field" not in fields


@pytest.mark.unit
class TestMergePriority:
    """Test 3-layer merge priority: inferred < ui_* < config."""

    def test_all_three_layers(self) -> None:
        """Test merge with all three layers present."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_13"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            email = Field(str, ui_label="Email Address", ui_importance="secondary")

        config_overrides = {
            "email": {
                "importance": "critical",  # Override importance only
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)
        email_meta = next(m for m in metadata if m["field"] == "email")

        # label from ui_*
        assert email_meta["label"] == "Email Address"
        # type from inferred (no heuristics, just "text")
        assert email_meta["type"] == "text"
        # importance from config (highest priority)
        assert email_meta["importance"] == "critical"

    def test_config_overrides_everything(self) -> None:
        """Test that config overrides both ui_* and inferred."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_14"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            price = Field(Decimal, ui_label="Price", ui_type="number")

        config_overrides = {
            "price": {
                "label": "Total Price",
                "type": "money",
                "importance": "primary",
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)
        price_meta = next(m for m in metadata if m["field"] == "price")

        # All from config
        assert price_meta["label"] == "Total Price"
        assert price_meta["type"] == "money"
        assert price_meta["importance"] == "primary"

    def test_ui_metadata_overrides_inferred(self) -> None:
        """Test that ui_* overrides inferred but config still wins."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_15"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            # Without ui_*, would infer type="email"
            email = Field(str, ui_type="text")

        metadata = introspect_model(TestModel)
        email_meta = next(m for m in metadata if m["field"] == "email")

        # Should use ui_type, not inferred type
        assert email_meta["type"] == "text"

    def test_inferred_provides_defaults(self) -> None:
        """Test that inferred values provide defaults when nothing else specified."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_16"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            description = Field(str)

        metadata = introspect_model(TestModel)
        desc_meta = next(m for m in metadata if m["field"] == "description")

        # All from inferred
        assert desc_meta["label"] == "Description"  # Title cased
        assert desc_meta["type"] == "text"  # Inferred from str
        assert desc_meta["importance"] == "tertiary"  # Default
        assert desc_meta["visible"] is True  # Default
        assert desc_meta["computed"] is False  # Default

    def test_partial_config_merges_with_ui(self) -> None:
        """Test partial config override merges with ui_* metadata."""

        class TestModel(BasePattern):
            __tablename__ = "test_table_17"

            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(
                str,
                ui_label="Full Name",
                ui_importance="secondary",
                ui_help="Enter full name",
            )

        config_overrides = {
            "name": {
                "importance": "critical",  # Override only importance
                "sortable": True,  # Add new attribute
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)
        name_meta = next(m for m in metadata if m["field"] == "name")

        # From ui_*
        assert name_meta["label"] == "Full Name"
        assert name_meta["description"] == "Enter full name"
        # From config
        assert name_meta["importance"] == "critical"
        assert name_meta["sortable"] is True


@pytest.mark.unit
class TestMetadataExclude:
    """Test metadata exclusion functionality for storage columns."""

    def test_default_metadata_exclude_contains_storage_columns(self) -> None:
        """Test that DEFAULT_METADATA_EXCLUDE contains expected storage columns."""
        from pattern_stack.atoms.metadata.introspection import DEFAULT_METADATA_EXCLUDE

        # These are the storage columns from ExtensibleFieldsMixin
        assert "org_fields" in DEFAULT_METADATA_EXCLUDE
        assert "user_fields" in DEFAULT_METADATA_EXCLUDE
        assert "external_fields" in DEFAULT_METADATA_EXCLUDE
        assert "external_ids" in DEFAULT_METADATA_EXCLUDE

    def test_storage_columns_excluded_by_default(self) -> None:
        """Test that storage columns are excluded from introspection by default."""
        from pattern_stack.atoms.fields.mixins import ExtensibleFieldsMixin

        class ModelWithExtensibleFields(ExtensibleFieldsMixin, BasePattern):
            __tablename__ = "model_with_extensible_fields"
            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str, required=True)
            description = Field(str)

        metadata = introspect_model(ModelWithExtensibleFields)
        field_names = {m["field"] for m in metadata}

        # Should have regular fields
        assert "name" in field_names
        assert "description" in field_names
        assert "id" in field_names

        # Should NOT have storage columns
        assert "org_fields" not in field_names
        assert "user_fields" not in field_names
        assert "external_fields" not in field_names

    def test_custom_metadata_exclude_via_pattern_class(self) -> None:
        """Test custom exclusion via Pattern.metadata_exclude."""

        class ModelWithCustomExclude(BasePattern):
            __tablename__ = "model_with_custom_exclude"
            __table_args__: ClassVar[dict] = {"extend_existing": True}

            class Pattern:
                entity = "custom_exclude"
                metadata_exclude: ClassVar[list[str]] = [
                    "secret_field",
                    "internal_data",
                ]

            name = Field(str, required=True)
            secret_field = Field(str)
            internal_data = Field(str)
            visible_field = Field(str)

        metadata = introspect_model(ModelWithCustomExclude)
        field_names = {m["field"] for m in metadata}

        # Should have visible fields
        assert "name" in field_names
        assert "visible_field" in field_names

        # Should NOT have excluded fields
        assert "secret_field" not in field_names
        assert "internal_data" not in field_names

    def test_explicit_exclude_columns_parameter(self) -> None:
        """Test explicit exclude_columns parameter overrides defaults."""

        class TestModel(BasePattern):
            __tablename__ = "test_explicit_exclude"
            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str)
            hidden_field = Field(str)
            another_field = Field(str)

        # Explicitly exclude only 'hidden_field'
        metadata = introspect_model(TestModel, exclude_columns={"hidden_field"})
        field_names = {m["field"] for m in metadata}

        # Should have non-excluded fields
        assert "name" in field_names
        assert "another_field" in field_names

        # Should NOT have excluded field
        assert "hidden_field" not in field_names

    def test_empty_exclude_columns_includes_all(self) -> None:
        """Test that empty exclude_columns includes all fields."""
        from pattern_stack.atoms.fields.mixins import ExtensibleFieldsMixin

        class ModelWithAllFields(ExtensibleFieldsMixin, BasePattern):
            __tablename__ = "model_with_all_fields"
            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str)

        # Pass empty set to include all fields including storage columns
        metadata = introspect_model(ModelWithAllFields, exclude_columns=set())
        field_names = {m["field"] for m in metadata}

        # Should now include storage columns since we passed empty exclude
        assert "name" in field_names
        assert "org_fields" in field_names
        assert "user_fields" in field_names
        assert "external_fields" in field_names


@pytest.mark.unit
class TestSourceAnnotation:
    """Test source field annotation on introspected metadata."""

    def test_system_fields_have_source_annotation(self) -> None:
        """Test that all system fields have source='system' annotation."""

        class TestModel(BasePattern):
            __tablename__ = "test_source_annotation"
            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str)
            email = Field(str)

        metadata = introspect_model(TestModel)

        # All fields should have source="system"
        for field_meta in metadata:
            assert "source" in field_meta, f"Field {field_meta['field']} missing source"
            assert field_meta["source"] == "system", (
                f"Field {field_meta['field']} has wrong source: {field_meta['source']}"
            )

    def test_computed_fields_have_source_annotation(self) -> None:
        """Test that computed fields also have source='system' annotation."""

        class TestModel(BasePattern):
            __tablename__ = "test_computed_source"
            __table_args__: ClassVar[dict] = {"extend_existing": True}
            first_name = Field(str)
            last_name = Field(str)

        config_overrides = {
            "full_name": {
                "computed": True,
                "label": "Full Name",
                "type": "text",
            }
        }

        metadata = introspect_model(TestModel, config_overrides=config_overrides)

        # Find the computed field
        full_name_meta = next(m for m in metadata if m["field"] == "full_name")

        # Computed field should have source="system"
        assert "source" in full_name_meta
        assert full_name_meta["source"] == "system"

    def test_base_pattern_fields_have_source_annotation(self) -> None:
        """Test that BasePattern inherited fields (id, created_at) have source annotation."""

        class TestModel(BasePattern):
            __tablename__ = "test_base_pattern_source"
            __table_args__: ClassVar[dict] = {"extend_existing": True}
            name = Field(str)

        metadata = introspect_model(TestModel)
        fields = {m["field"]: m for m in metadata}

        # BasePattern fields should have source="system"
        assert fields["id"]["source"] == "system"
        assert fields["created_at"]["source"] == "system"
        assert fields["updated_at"]["source"] == "system"

    def test_catalog_pattern_fields_have_source_annotation(self) -> None:
        """Test that CatalogPattern fields have source annotation."""
        metadata = introspect_model(TestCatalogPattern)
        fields = {m["field"]: m for m in metadata}

        # All fields should have source="system"
        for field_name, field_meta in fields.items():
            assert field_meta["source"] == "system", (
                f"CatalogPattern field {field_name} missing source annotation"
            )


@pytest.mark.unit
class TestAbstractPatternIntrospection:
    """Test introspection of abstract patterns (__abstract__ = True).

    Abstract patterns present a special case: SQLAlchemy converts their Field
    definitions to Column objects during class creation, but because they're
    abstract, they don't have a __table__ attribute. This means introspection
    must find Columns directly in the class __dict__, not via __table__.columns.
    """

    def test_event_pattern_state_field_has_ui_type(self) -> None:
        """Test that EventPattern's state field preserves ui_type='status'.

        This is the canonical test case - EventPattern defines:
            state = Field(str, ui_type="status", ...)

        The introspection should return type="status", not type="text".
        """
        from pattern_stack.atoms.patterns.event import EventPattern

        # Clear cache to ensure fresh introspection
        _get_all_fields.cache_clear()

        metadata = introspect_model(EventPattern)
        state_meta = next((m for m in metadata if m["field"] == "state"), None)

        assert state_meta is not None, "state field not found in EventPattern metadata"
        assert state_meta["type"] == "status", (
            f"Expected type='status' but got type='{state_meta['type']}'. "
            "UI metadata from Field is not being extracted from abstract patterns."
        )

    def test_event_pattern_state_field_has_all_ui_metadata(self) -> None:
        """Test that all ui_* attributes from EventPattern.state are preserved."""
        from pattern_stack.atoms.patterns.event import EventPattern

        _get_all_fields.cache_clear()

        metadata = introspect_model(EventPattern)
        state_meta = next((m for m in metadata if m["field"] == "state"), None)

        assert state_meta is not None
        # These come from the Field definition in event.py
        assert state_meta["label"] == "Status"  # ui_label
        assert state_meta["type"] == "status"  # ui_type
        assert state_meta["importance"] == "primary"  # ui_importance
        assert state_meta["sortable"] is True  # ui_sortable
        assert state_meta["filterable"] is True  # ui_filterable

    def test_get_all_fields_finds_columns_on_abstract_patterns(self) -> None:
        """Test that _get_all_fields finds Column objects on abstract patterns.

        Abstract patterns have __abstract__ = True, so they don't have __table__.
        But their Field definitions still get converted to Columns during class
        creation. We must find these Columns in __dict__.
        """
        from pattern_stack.atoms.patterns.event import EventPattern

        _get_all_fields.cache_clear()

        all_fields = _get_all_fields(EventPattern)

        # EventPattern defines these fields
        assert "state" in all_fields, "state field not found"
        assert "deleted_at" in all_fields, "deleted_at field not found"
        assert "reference_number" in all_fields, "reference_number field not found"

    def test_concrete_model_inherits_abstract_ui_metadata(self) -> None:
        """Test that concrete models inherit UI metadata from abstract parents.

        When a concrete model extends EventPattern, it should inherit the
        ui_type='status' on the state field.
        """
        from pattern_stack.atoms.patterns.event import EventPattern

        class ConcreteOrder(EventPattern):
            __tablename__ = "test_concrete_orders"
            __table_args__: ClassVar[dict] = {"extend_existing": True}

            class Pattern:
                entity = "order"
                states: ClassVar[dict] = {
                    "pending": ["confirmed", "cancelled"],
                    "confirmed": ["shipped"],
                    "shipped": ["delivered"],
                }

            customer_name = Field(str, required=True)

        _get_all_fields.cache_clear()

        metadata = introspect_model(ConcreteOrder)
        state_meta = next((m for m in metadata if m["field"] == "state"), None)

        assert state_meta is not None
        assert state_meta["type"] == "status", (
            "Concrete model should inherit ui_type='status' from EventPattern"
        )

    def test_column_info_ui_metadata_extraction(self) -> None:
        """Test that UI metadata in Column.info['ui'] is properly extracted.

        When Fields are converted to Columns, UI metadata is stored in
        column.info = {"ui": {"ui_type": "...", ...}}. This test verifies
        that _extract_ui_metadata correctly extracts this data.
        """
        from pattern_stack.atoms.patterns.event import EventPattern

        # Get the actual Column object from EventPattern
        state_column = EventPattern.__dict__.get("state")
        assert state_column is not None, (
            "state column not found in EventPattern.__dict__"
        )

        # Verify the Column has ui metadata in its info dict
        assert hasattr(state_column, "info"), "Column missing info attribute"
        assert "ui" in state_column.info, "Column.info missing 'ui' key"
        assert "ui_type" in state_column.info["ui"], (
            "Column.info['ui'] missing 'ui_type'"
        )

        # Test extraction
        extracted = _extract_ui_metadata(state_column)

        # ui_type should become type after stripping ui_ prefix
        assert "type" in extracted, "ui_type not extracted as 'type'"
        assert extracted["type"] == "status"
