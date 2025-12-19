"""Tests for Field UI metadata functionality (BE-163).

This test module verifies that Field accepts UI metadata parameters
and properly stores them for runtime introspection.

Tests cover:
- Basic UI metadata storage on Field instances
- Auto-detection logic (ui_sortable, ui_filterable, ui_help)
- Persistence to SQLAlchemy Column.info
- Type definitions (UIType, UIImportance)
- Integration with BasePattern
- Backward compatibility
- Field.__repr__ output
"""

from decimal import Decimal
from typing import TYPE_CHECKING, Any, ClassVar
from uuid import UUID

from sqlalchemy import inspect

from pattern_stack.atoms.patterns import BasePattern, Field

if TYPE_CHECKING:
    from pattern_stack.atoms.patterns.fields import UIImportance, UIType


class TestUIMetadataBasics:
    """Test basic UI metadata functionality."""

    def test_field_accepts_all_ui_parameters(self):
        """Test that Field accepts all ui_* parameters without errors."""

        class TestPattern(BasePattern):
            __tablename__ = "test_ui_params"

            name = Field(
                str,
                required=True,
                ui_label="Product Name",
                ui_type="text",
                ui_importance="primary",
                ui_group="Basic Info",
                ui_sortable=True,
                ui_filterable=True,
                ui_format={"case": "title"},
                ui_visible=True,
                ui_help="Enter the product name",
                ui_placeholder="e.g., Premium Widget",
            )

        # Should create without errors
        obj = TestPattern(name="Test")
        assert obj.name == "Test"

    def test_ui_metadata_stored_on_field_instance(self):
        """Test that UI metadata is accessible on Field instances."""

        field = Field(
            str,
            ui_label="Email Address",
            ui_type="email",
            ui_importance="primary",
            ui_help="Your contact email",
        )

        assert field.ui_label == "Email Address"
        assert field.ui_type == "email"
        assert field.ui_importance == "primary"
        assert field.ui_help == "Your contact email"

    def test_ui_metadata_defaults(self):
        """Test that UI metadata has sensible defaults."""

        field = Field(str)

        assert field.ui_label is None
        assert field.ui_type is None
        assert field.ui_importance == "tertiary"  # Default
        assert field.ui_group is None
        # These auto-detect from index=False (default)
        assert field.ui_sortable is False
        assert field.ui_filterable is False
        assert field.ui_format is None
        assert field.ui_visible is True  # Default
        assert field.ui_help is None
        assert field.ui_placeholder is None

    def test_ui_label_storage(self):
        """Test ui_label parameter is stored correctly."""
        field = Field(str, ui_label="Display Name")
        assert field.ui_label == "Display Name"

        field_no_label = Field(str)
        assert field_no_label.ui_label is None

    def test_ui_type_storage(self):
        """Test ui_type parameter is stored correctly."""
        field = Field(str, ui_type="email")
        assert field.ui_type == "email"

        field_no_type = Field(str)
        assert field_no_type.ui_type is None

    def test_ui_importance_storage(self):
        """Test ui_importance parameter is stored correctly."""
        field_primary = Field(str, ui_importance="primary")
        assert field_primary.ui_importance == "primary"

        field_secondary = Field(str, ui_importance="secondary")
        assert field_secondary.ui_importance == "secondary"

        field_default = Field(str)
        assert field_default.ui_importance == "tertiary"

    def test_ui_group_storage(self):
        """Test ui_group parameter is stored correctly."""
        field = Field(str, ui_group="Contact Information")
        assert field.ui_group == "Contact Information"

        field_no_group = Field(str)
        assert field_no_group.ui_group is None

    def test_ui_format_storage(self):
        """Test ui_format parameter is stored correctly."""
        format_config = {"currency": "USD", "decimals": 2}
        field = Field(Decimal, ui_format=format_config)

        assert field.ui_format == format_config
        assert field.ui_format is not format_config  # Should be a copy

    def test_ui_visible_storage(self):
        """Test ui_visible parameter is stored correctly."""
        field_visible = Field(str, ui_visible=True)
        assert field_visible.ui_visible is True

        field_hidden = Field(str, ui_visible=False)
        assert field_hidden.ui_visible is False

        field_default = Field(str)
        assert field_default.ui_visible is True

    def test_ui_placeholder_storage(self):
        """Test ui_placeholder parameter is stored correctly."""
        field = Field(str, ui_placeholder="Enter your email")
        assert field.ui_placeholder == "Enter your email"

        field_no_placeholder = Field(str)
        assert field_no_placeholder.ui_placeholder is None

    def test_ui_reference_storage(self):
        """Test ui_reference parameter is stored correctly."""
        # Test ui_reference storage on Field instance (no FK needed for storage test)
        field = Field(
            UUID,
            ui_type="entity",
            ui_reference={"entity": "categories", "display_field": "name"},
        )
        assert field.ui_reference is not None
        assert field.ui_reference["entity"] == "categories"
        assert field.ui_reference["display_field"] == "name"

        field_no_ref = Field(str)
        assert field_no_ref.ui_reference is None

    def test_ui_reference_validation_missing_entity(self):
        """Test ui_reference raises ValueError when entity key is missing."""
        import pytest

        with pytest.raises(ValueError, match="must be a dict with 'entity' key"):
            Field(UUID, ui_reference={"display_field": "name"})

    def test_ui_reference_validation_not_dict(self):
        """Test ui_reference raises ValueError when not a dict."""
        import pytest

        with pytest.raises(ValueError, match="must be a dict with 'entity' key"):
            Field(UUID, ui_reference="categories")  # type: ignore

    def test_ui_reference_minimal_valid(self):
        """Test ui_reference works with just entity key."""
        field = Field(UUID, ui_reference={"entity": "users"})
        assert field.ui_reference == {"entity": "users"}

    def test_ui_reference_stored_in_column_info(self):
        """Test that ui_reference is stored in Column.info."""

        class EntityRefModel(BasePattern):
            __tablename__ = "test_entity_ref_model"

            # Test ui_reference without actual FK (just metadata)
            category_id = Field(
                UUID,
                ui_type="entity",
                ui_reference={"entity": "categories", "display_field": "name"},
            )

        mapper = inspect(EntityRefModel)
        category_column = mapper.columns["category_id"]

        assert "ui" in category_column.info
        ui_meta = category_column.info["ui"]

        assert "ui_reference" in ui_meta
        assert ui_meta["ui_reference"]["entity"] == "categories"
        assert ui_meta["ui_reference"]["display_field"] == "name"


class TestUIMetadataAutoDetection:
    """Test auto-detection of UI metadata from field configuration."""

    def test_ui_sortable_auto_detects_from_index_true(self):
        """Test that ui_sortable defaults to True when index=True."""
        field = Field(str, index=True)
        assert field.ui_sortable is True

    def test_ui_sortable_auto_detects_from_index_false(self):
        """Test that ui_sortable defaults to False when index=False."""
        field = Field(str, index=False)
        assert field.ui_sortable is False

    def test_ui_sortable_explicit_overrides_auto_detection(self):
        """Test explicit ui_sortable overrides auto-detection."""
        # index=True but ui_sortable=False explicitly
        field = Field(str, index=True, ui_sortable=False)
        assert field.ui_sortable is False

        # index=False but ui_sortable=True explicitly
        field2 = Field(str, index=False, ui_sortable=True)
        assert field2.ui_sortable is True

    def test_ui_filterable_auto_detects_from_index_true(self):
        """Test that ui_filterable defaults to True when index=True."""
        field = Field(str, index=True)
        assert field.ui_filterable is True

    def test_ui_filterable_auto_detects_from_index_false(self):
        """Test that ui_filterable defaults to False when index=False."""
        field = Field(str, index=False)
        assert field.ui_filterable is False

    def test_ui_filterable_explicit_overrides_auto_detection(self):
        """Test explicit ui_filterable overrides auto-detection."""
        # index=True but ui_filterable=False explicitly
        field = Field(str, index=True, ui_filterable=False)
        assert field.ui_filterable is False

        # index=False but ui_filterable=True explicitly
        field2 = Field(str, index=False, ui_filterable=True)
        assert field2.ui_filterable is True

    def test_ui_help_auto_detects_from_description(self):
        """Test that ui_help defaults to description."""
        field = Field(str, description="Product identifier")
        assert field.ui_help == "Product identifier"

    def test_ui_help_explicit_overrides_auto_detection(self):
        """Test explicit ui_help overrides auto-detection."""
        field = Field(
            str, description="Database description", ui_help="User-friendly help text"
        )
        assert field.ui_help == "User-friendly help text"
        # description is still stored separately
        assert field.description == "Database description"

    def test_ui_help_none_when_no_description(self):
        """Test ui_help is None when no description provided."""
        field = Field(str)
        assert field.ui_help is None

    def test_all_auto_detection_together(self):
        """Test all auto-detection features work together."""
        field = Field(str, index=True, description="Indexed field with description")

        # Auto-detected values
        assert field.ui_sortable is True
        assert field.ui_filterable is True
        assert field.ui_help == "Indexed field with description"

    def test_no_auto_detection_when_all_explicit(self):
        """Test that explicit values always take precedence."""
        field = Field(
            str,
            index=True,
            description="DB description",
            ui_sortable=False,
            ui_filterable=False,
            ui_help="Custom help",
        )

        # All should use explicit values, not auto-detected
        assert field.ui_sortable is False  # Not auto-detected from index
        assert field.ui_filterable is False  # Not auto-detected from index
        assert field.ui_help == "Custom help"  # Not auto-detected from description


class TestUIMetadataColumnInfo:
    """Test that UI metadata is persisted to Column.info."""

    def test_ui_metadata_stored_in_column_info(self):
        """Test that UI metadata is stored in Column's info dict."""

        class Product(BasePattern):
            __tablename__ = "test_products_ui"

            price = Field(
                Decimal,
                required=True,
                ui_type="money",
                ui_label="Price",
                ui_importance="primary",
                ui_format={"currency": "USD", "decimals": 2},
            )

        # Get the SQLAlchemy column
        mapper = inspect(Product)
        price_column = mapper.columns["price"]

        # Check that UI metadata is in info dict
        assert "ui" in price_column.info
        ui_meta = price_column.info["ui"]

        assert ui_meta["ui_type"] == "money"
        assert ui_meta["ui_label"] == "Price"
        assert ui_meta["ui_importance"] == "primary"
        assert ui_meta["ui_format"] == {"currency": "USD", "decimals": 2}

    def test_only_explicit_ui_metadata_stored_in_column_info(self):
        """Test that only explicitly set values are stored, not auto-detected."""

        class Product(BasePattern):
            __tablename__ = "test_products_auto_detect"

            # index=True will auto-detect ui_sortable and ui_filterable
            # But they should NOT be stored in Column.info
            name = Field(str, index=True, ui_label="Name")

        mapper = inspect(Product)
        name_column = mapper.columns["name"]

        # Should have ui metadata
        assert "ui" in name_column.info
        ui_meta = name_column.info["ui"]

        # ui_label should be present (explicit)
        assert "ui_label" in ui_meta
        assert ui_meta["ui_label"] == "Name"

        # ui_sortable and ui_filterable should NOT be in Column.info
        # (they were auto-detected, not explicitly set)
        assert "ui_sortable" not in ui_meta
        assert "ui_filterable" not in ui_meta

    def test_only_non_default_ui_values_stored(self):
        """Test that only non-default values are stored in Column.info."""

        class Product(BasePattern):
            __tablename__ = "test_products_minimal_ui"

            name = Field(str, ui_label="Name")  # Only ui_label set

        mapper = inspect(Product)
        name_column = mapper.columns["name"]

        # Should have ui metadata
        assert "ui" in name_column.info
        ui_meta = name_column.info["ui"]

        # Only ui_label should be present
        assert "ui_label" in ui_meta
        assert ui_meta["ui_label"] == "Name"

        # Defaults should not be stored
        assert "ui_importance" not in ui_meta  # tertiary is default
        assert "ui_visible" not in ui_meta  # True is default

    def test_no_ui_key_when_no_metadata_set(self):
        """Test that Column.info doesn't have 'ui' key if no UI metadata set."""

        class Product(BasePattern):
            __tablename__ = "test_products_no_ui"

            sku = Field(str, required=True)  # No UI metadata

        mapper = inspect(Product)
        sku_column = mapper.columns["sku"]

        # Should not have 'ui' in info if no UI metadata was set
        assert "ui" not in sku_column.info

    def test_ui_visible_false_stored_in_column_info(self):
        """Test that ui_visible=False is stored (non-default)."""

        class Product(BasePattern):
            __tablename__ = "test_products_hidden"

            internal_id = Field(str, ui_visible=False)

        mapper = inspect(Product)
        internal_id_column = mapper.columns["internal_id"]

        assert "ui" in internal_id_column.info
        ui_meta = internal_id_column.info["ui"]

        assert "ui_visible" in ui_meta
        assert ui_meta["ui_visible"] is False

    def test_ui_importance_non_tertiary_stored(self):
        """Test that non-default ui_importance values are stored."""

        class Product(BasePattern):
            __tablename__ = "test_products_importance"

            name = Field(str, ui_importance="primary")
            description = Field(str, ui_importance="secondary")
            meta_data = Field(str)  # tertiary is default

        mapper = inspect(Product)

        # primary should be stored
        name_column = mapper.columns["name"]
        assert "ui" in name_column.info
        assert name_column.info["ui"]["ui_importance"] == "primary"

        # secondary should be stored
        description_column = mapper.columns["description"]
        assert "ui" in description_column.info
        assert description_column.info["ui"]["ui_importance"] == "secondary"

        # tertiary (default) should NOT be stored
        meta_data_column = mapper.columns["meta_data"]
        assert "ui" not in meta_data_column.info

    def test_explicit_ui_sortable_stored_in_column_info(self):
        """Test that explicitly set ui_sortable/ui_filterable are stored."""

        class Product(BasePattern):
            __tablename__ = "test_products_explicit_sortable"

            # Explicitly set ui_sortable=True (even though index=False)
            name = Field(str, index=False, ui_sortable=True)

        mapper = inspect(Product)
        name_column = mapper.columns["name"]

        assert "ui" in name_column.info
        ui_meta = name_column.info["ui"]

        # Explicitly set ui_sortable should be stored
        assert "ui_sortable" in ui_meta
        assert ui_meta["ui_sortable"] is True


class TestUIMetadataTypes:
    """Test UI type definitions and usage."""

    def test_all_valid_ui_type_values(self):
        """Test all valid UIType literal values."""

        valid_types: list[UIType] = [
            "text",
            "longtext",
            "number",
            "money",
            "date",
            "datetime",
            "enum",
            "boolean",
            "uuid",
            "email",
            "url",
            "phone",
        ]

        for ui_type in valid_types:
            field = Field(str, ui_type=ui_type)
            assert field.ui_type == ui_type

    def test_all_valid_ui_importance_values(self):
        """Test all valid UIImportance literal values."""

        valid_importance: list[UIImportance] = ["primary", "secondary", "tertiary"]

        for importance in valid_importance:
            field = Field(str, ui_importance=importance)
            assert field.ui_importance == importance

    def test_ui_format_dict_storage(self):
        """Test that ui_format dict is properly stored."""

        format_config = {
            "currency": "USD",
            "decimals": 2,
            "thousands_separator": ",",
        }

        field = Field(Decimal, ui_format=format_config)

        assert field.ui_format == format_config
        # Verify it's a copy (not shared reference)
        format_config["decimals"] = 3
        assert field.ui_format["decimals"] == 2  # Should still be 2

    def test_ui_format_not_shared_between_fields(self):
        """Test that ui_format dict is not shared between Field instances."""

        format1: dict[str, Any] = {"currency": "USD"}
        field1 = Field(Decimal, ui_format=format1)

        format2: dict[str, Any] = {"currency": "EUR"}
        field2 = Field(Decimal, ui_format=format2)

        # Modifying original dicts should not affect fields
        format1["decimals"] = 2
        format2["decimals"] = 3

        assert field1.ui_format is not None and "decimals" not in field1.ui_format
        assert field2.ui_format is not None and "decimals" not in field2.ui_format

    def test_ui_type_text_variants(self):
        """Test text-based ui_type values."""
        field_text = Field(str, ui_type="text")
        assert field_text.ui_type == "text"

        field_longtext = Field(str, ui_type="longtext")
        assert field_longtext.ui_type == "longtext"

        field_email = Field(str, ui_type="email")
        assert field_email.ui_type == "email"

        field_url = Field(str, ui_type="url")
        assert field_url.ui_type == "url"

    def test_ui_type_numeric_variants(self):
        """Test numeric ui_type values."""
        field_number = Field(int, ui_type="number")
        assert field_number.ui_type == "number"

        field_money = Field(Decimal, ui_type="money")
        assert field_money.ui_type == "money"

    def test_ui_type_temporal_variants(self):
        """Test temporal ui_type values."""
        from datetime import date, datetime

        field_date = Field(date, ui_type="date")
        assert field_date.ui_type == "date"

        field_datetime = Field(datetime, ui_type="datetime")
        assert field_datetime.ui_type == "datetime"


class TestUIMetadataIntegration:
    """Test UI metadata with real-world patterns."""

    def test_product_catalog_with_ui_metadata(self):
        """Test UI metadata on a product catalog model."""

        class Product(BasePattern):
            __tablename__ = "test_products_catalog"

            name = Field(
                str,
                required=True,
                max_length=200,
                index=True,
                ui_label="Product Name",
                ui_type="text",
                ui_importance="primary",
                ui_placeholder="Enter product name",
            )

            sku = Field(
                str,
                required=True,
                unique=True,
                max_length=50,
                ui_label="SKU",
                ui_type="text",
                ui_importance="secondary",
                ui_help="Stock Keeping Unit identifier",
            )

            price = Field(
                Decimal,
                required=True,
                min=0,
                ui_label="Price",
                ui_type="money",
                ui_importance="primary",
                ui_format={"currency": "USD", "decimals": 2},
            )

            is_active = Field(
                bool,
                default=True,
                ui_label="Active",
                ui_type="boolean",
                ui_importance="secondary",
            )

        # Create instance
        product = Product(
            name="Widget", sku="WDG-001", price=Decimal("29.99"), is_active=True
        )

        # Verify basic functionality
        assert product.name == "Widget"
        assert product.sku == "WDG-001"
        assert product.price == Decimal("29.99")
        assert product.is_active is True

        # Verify UI metadata is accessible via Column.info
        mapper = inspect(Product)

        price_column = mapper.columns["price"]
        assert price_column.info["ui"]["ui_type"] == "money"
        assert price_column.info["ui"]["ui_label"] == "Price"
        assert price_column.info["ui"]["ui_importance"] == "primary"

        name_column = mapper.columns["name"]
        assert name_column.info["ui"]["ui_label"] == "Product Name"

    def test_user_registration_form_metadata(self):
        """Test UI metadata for a user registration model."""

        class UserRegistration(BasePattern):
            __tablename__ = "test_user_registration"

            email = Field(
                str,
                required=True,
                unique=True,
                ui_label="Email Address",
                ui_type="email",
                ui_importance="primary",
                ui_placeholder="you@example.com",
                ui_help="We'll never share your email",
            )

            password = Field(
                str,
                required=True,
                ui_label="Password",
                ui_type="text",
                ui_importance="primary",
                ui_placeholder="Min 8 characters",
                ui_visible=False,  # Hide in lists
            )

            phone = Field(
                str,
                ui_label="Phone Number",
                ui_type="phone",
                ui_importance="secondary",
                ui_placeholder="+1 (555) 123-4567",
            )

        # Verify metadata stored correctly
        mapper = inspect(UserRegistration)

        email_column = mapper.columns["email"]
        assert email_column.info["ui"]["ui_type"] == "email"
        assert email_column.info["ui"]["ui_importance"] == "primary"

        password_column = mapper.columns["password"]
        assert password_column.info["ui"]["ui_visible"] is False

    def test_multiple_fields_different_metadata(self):
        """Test model with multiple fields having different UI metadata."""

        class ComplexModel(BasePattern):
            __tablename__ = "test_complex_model"

            # Primary field with full metadata
            title = Field(
                str,
                required=True,
                index=True,
                ui_label="Title",
                ui_type="text",
                ui_importance="primary",
                ui_group="Basic",
            )

            # Secondary field with partial metadata
            description = Field(
                str,
                ui_label="Description",
                ui_type="longtext",
                ui_importance="secondary",
                ui_group="Basic",
            )

            # Tertiary field with minimal metadata
            internal_notes = Field(
                str, ui_label="Internal Notes", ui_importance="tertiary"
            )

            # Field with no UI metadata
            meta_data = Field(str)

        mapper = inspect(ComplexModel)

        # title should have full metadata
        title_column = mapper.columns["title"]
        assert "ui" in title_column.info
        assert title_column.info["ui"]["ui_importance"] == "primary"

        # description should have metadata
        description_column = mapper.columns["description"]
        assert "ui" in description_column.info
        assert description_column.info["ui"]["ui_type"] == "longtext"

        # internal_notes should have minimal metadata (tertiary not stored)
        internal_notes_column = mapper.columns["internal_notes"]
        assert "ui" in internal_notes_column.info
        assert "ui_label" in internal_notes_column.info["ui"]
        assert "ui_importance" not in internal_notes_column.info["ui"]

        # meta_data should have no UI metadata
        meta_data_column = mapper.columns["meta_data"]
        assert "ui" not in meta_data_column.info


class TestUIMetadataBackwardCompatibility:
    """Test that existing code without UI metadata continues to work."""

    def test_field_without_ui_parameters(self):
        """Test that Field works exactly as before without UI parameters."""

        class OldPattern(BasePattern):
            __tablename__ = "test_old_pattern"

            # Old-style Field definitions
            name = Field(str, required=True, max_length=100)
            age = Field(int, min=0, max=150)
            status = Field(str, default="active", choices=["active", "inactive"])

        obj = OldPattern(name="Test", age=25, status="active")

        assert obj.name == "Test"
        assert obj.age == 25
        assert obj.status == "active"

    def test_field_with_only_database_constraints(self):
        """Test Field with only database constraints (no UI metadata)."""

        class DatabasePattern(BasePattern):
            __tablename__ = "test_database_pattern"

            email = Field(str, required=True, unique=True, index=True)
            count = Field(int, default=0, min=0)
            status = Field(str, choices=["draft", "published"])

        obj = DatabasePattern(email="test@example.com", count=5, status="draft")

        assert obj.email == "test@example.com"
        assert obj.count == 5
        assert obj.status == "draft"

        # Verify no UI metadata in Column.info
        mapper = inspect(DatabasePattern)
        email_column = mapper.columns["email"]
        # Should not have 'ui' key (or it should be minimal from auto-detection storage)
        # Actually, since we don't store auto-detected values, there should be no 'ui' key
        assert "ui" not in email_column.info

    def test_existing_patterns_still_work(self):
        """Test that patterns from existing tests work unchanged."""

        class TestPattern(BasePattern):
            __tablename__ = "test_compat"

            class Pattern:
                entity = "test"
                field_defaults: ClassVar[dict[str, Any]] = {
                    "status": "draft",
                }

            name = Field(str, required=True)
            status = Field(str)

        obj = TestPattern(name="test")
        assert obj.status == "draft"  # field_defaults still work
        assert obj.name == "test"

    def test_field_with_foreign_key_no_ui_metadata(self):
        """Test Field with foreign key works without UI metadata."""

        class Parent(BasePattern):
            __tablename__ = "test_parent_fk"

            name = Field(str, required=True)

        class Child(BasePattern):
            __tablename__ = "test_child_fk"

            parent_id = Field(UUID, foreign_key="test_parent_fk.id", required=True)
            name = Field(str)

        # Should work without UI metadata
        mapper = inspect(Child)
        parent_id_column = mapper.columns["parent_id"]
        assert "ui" not in parent_id_column.info


class TestUIMetadataRepr:
    """Test Field.__repr__ with UI metadata."""

    def test_repr_includes_ui_label(self):
        """Test that __repr__ shows ui_label."""
        field = Field(str, required=True, ui_label="Email")
        repr_str = repr(field)

        assert "required=True" in repr_str
        assert "ui_label='Email'" in repr_str

    def test_repr_includes_ui_type(self):
        """Test that __repr__ shows ui_type."""
        field = Field(str, ui_type="email")
        repr_str = repr(field)

        assert "ui_type='email'" in repr_str

    def test_repr_includes_ui_importance_non_default(self):
        """Test that __repr__ shows ui_importance when not default."""
        field = Field(str, ui_importance="primary")
        repr_str = repr(field)

        assert "ui_importance='primary'" in repr_str

    def test_repr_excludes_default_ui_importance(self):
        """Test that __repr__ doesn't show default ui_importance."""
        field = Field(str, ui_label="Name")  # ui_importance is tertiary (default)
        repr_str = repr(field)

        assert "ui_label='Name'" in repr_str
        # Should not show ui_importance='tertiary' (default)
        assert "ui_importance" not in repr_str

    def test_repr_with_multiple_ui_parameters(self):
        """Test __repr__ with multiple UI parameters."""
        field = Field(
            str,
            required=True,
            unique=True,
            ui_label="Email",
            ui_type="email",
            ui_importance="primary",
        )
        repr_str = repr(field)

        # Should include all non-default values
        assert "required=True" in repr_str
        assert "unique=True" in repr_str
        assert "ui_label='Email'" in repr_str
        assert "ui_type='email'" in repr_str
        assert "ui_importance='primary'" in repr_str

    def test_repr_without_ui_metadata(self):
        """Test __repr__ for Field without UI metadata."""
        field = Field(str, required=True, max_length=100)
        repr_str = repr(field)

        # Should only show database constraints, no UI metadata
        assert "required=True" in repr_str
        assert "ui_label" not in repr_str
        assert "ui_type" not in repr_str
        assert "ui_importance" not in repr_str

    def test_repr_with_ui_importance_secondary(self):
        """Test __repr__ shows secondary importance."""
        field = Field(str, ui_importance="secondary")
        repr_str = repr(field)

        assert "ui_importance='secondary'" in repr_str


class TestUIMetadataEdgeCases:
    """Test edge cases and special scenarios."""

    def test_ui_format_empty_dict(self):
        """Test ui_format with empty dict."""
        field = Field(str, ui_format={})
        assert field.ui_format == {}

    def test_ui_format_nested_dict(self):
        """Test ui_format with nested dict."""
        format_config = {"display": {"prefix": "$", "suffix": " USD"}, "decimals": 2}
        field = Field(Decimal, ui_format=format_config)

        assert field.ui_format == format_config
        # Verify it's a copy
        format_config["decimals"] = 3
        assert field.ui_format["decimals"] == 2

    def test_ui_label_empty_string(self):
        """Test ui_label with empty string."""
        field = Field(str, ui_label="")
        assert field.ui_label == ""

    def test_ui_help_empty_string(self):
        """Test ui_help with empty string."""
        field = Field(str, ui_help="")
        assert field.ui_help == ""

    def test_ui_placeholder_empty_string(self):
        """Test ui_placeholder with empty string."""
        field = Field(str, ui_placeholder="")
        assert field.ui_placeholder == ""

    def test_all_ui_parameters_together(self):
        """Test Field with all UI parameters set."""
        field = Field(
            str,
            required=True,
            ui_label="Full Field",
            ui_type="email",
            ui_importance="primary",
            ui_group="Contact",
            ui_sortable=True,
            ui_filterable=True,
            ui_format={"validation": "email"},
            ui_visible=True,
            ui_help="Enter your email address",
            ui_placeholder="user@example.com",
        )

        assert field.ui_label == "Full Field"
        assert field.ui_type == "email"
        assert field.ui_importance == "primary"
        assert field.ui_group == "Contact"
        assert field.ui_sortable is True
        assert field.ui_filterable is True
        assert field.ui_format == {"validation": "email"}
        assert field.ui_visible is True
        assert field.ui_help == "Enter your email address"
        assert field.ui_placeholder == "user@example.com"

    def test_ui_metadata_with_field_inheritance(self):
        """Test UI metadata works with Field across multiple models."""

        # Note: Field instances can't be reused across models
        # This test verifies that creating similar fields works

        class User(BasePattern):
            __tablename__ = "test_user_email"

            email = Field(
                str,
                required=True,
                unique=True,
                ui_label="Email",
                ui_type="email",
                ui_importance="primary",
            )

        class Contact(BasePattern):
            __tablename__ = "test_contact_email"

            email = Field(
                str,
                required=True,
                unique=True,
                ui_label="Email",
                ui_type="email",
                ui_importance="primary",
            )

        # Both should have independent UI metadata
        user_mapper = inspect(User)
        contact_mapper = inspect(Contact)

        assert user_mapper.columns["email"].info["ui"]["ui_type"] == "email"
        assert contact_mapper.columns["email"].info["ui"]["ui_type"] == "email"

    def test_ui_group_for_field_organization(self):
        """Test ui_group for organizing fields into groups."""

        class FormModel(BasePattern):
            __tablename__ = "test_form_groups"

            # Contact group
            email = Field(str, ui_label="Email", ui_group="Contact")
            phone = Field(str, ui_label="Phone", ui_group="Contact")

            # Address group
            street = Field(str, ui_label="Street", ui_group="Address")
            city = Field(str, ui_label="City", ui_group="Address")

            # Personal group
            age = Field(int, ui_label="Age", ui_group="Personal")

        mapper = inspect(FormModel)

        # Verify groups stored correctly
        assert mapper.columns["email"].info["ui"]["ui_group"] == "Contact"
        assert mapper.columns["phone"].info["ui"]["ui_group"] == "Contact"
        assert mapper.columns["street"].info["ui"]["ui_group"] == "Address"
        assert mapper.columns["city"].info["ui"]["ui_group"] == "Address"
        assert mapper.columns["age"].info["ui"]["ui_group"] == "Personal"
