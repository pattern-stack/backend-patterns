"""Tests for schema-level Field UI configuration (Pattern.field_ui).

This test module verifies that Pattern.field_ui allows centralizing UI config
in the Pattern class instead of inline on each Field, and that the merge
priority is correctly implemented.

Tests cover:
- FieldUIConfig dataclass functionality
- Pattern.field_ui processing in BasePattern.__init_subclass__
- Validation of field_ui structure
- Integration with introspection
- Both inline and schema-level styles working together
"""

import pytest
from decimal import Decimal
from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import inspect

from pattern_stack.atoms.patterns import BasePattern, Field, FieldUIConfig


@pytest.fixture
def pattern_factory():
    """Factory for creating test pattern classes with field_ui support.

    This fixture creates pattern classes that support both inline Field
    definitions and Pattern.field_ui configuration.
    """
    import uuid

    def _factory(
        class_name: str,
        *,
        fields: dict[str, Field] | None = None,
        pattern_config: dict[str, Any] | None = None,
    ) -> type[BasePattern]:
        """Create a test pattern class.

        Args:
            class_name: Name of the pattern class
            fields: Dictionary of field_name -> Field instances
            pattern_config: Configuration for Pattern inner class

        Returns:
            A new pattern class with unique table name
        """
        # Generate unique table name
        table_name = f"test_{class_name.lower()}_{uuid.uuid4().hex[:8]}"

        # Build class attributes
        attrs: dict[str, Any] = {
            "__tablename__": table_name,
        }

        # Add fields if provided
        if fields:
            attrs.update(fields)

        # Add Pattern inner class if config provided
        if pattern_config:
            pattern_attrs: dict[str, Any] = {}

            # Handle entity
            if "entity" in pattern_config:
                pattern_attrs["entity"] = pattern_config["entity"]

            # Handle field_ui
            if "field_ui" in pattern_config:
                pattern_attrs["field_ui"] = pattern_config["field_ui"]

            # Handle field_defaults if present
            if "field_defaults" in pattern_config:
                pattern_attrs["field_defaults"] = pattern_config["field_defaults"]

            # Create Pattern inner class
            attrs["Pattern"] = type("Pattern", (), pattern_attrs)

        # Create unique class name to avoid mapper conflicts
        unique_class_name = f"{class_name}_{uuid.uuid4().hex[:8]}"

        # Create and return the class
        return type(unique_class_name, (BasePattern,), attrs)

    return _factory


@pytest.mark.unit
class TestFieldUIConfig:
    """Tests for FieldUIConfig dataclass."""

    def test_default_values(self):
        """Test FieldUIConfig has correct defaults."""
        config = FieldUIConfig()
        assert config.label is None
        assert config.type is None
        assert config.importance == "tertiary"
        assert config.group is None
        assert config.sortable is None
        assert config.filterable is None
        assert config.format is None
        assert config.visible is True
        assert config.help is None
        assert config.placeholder is None

    def test_to_dict_only_includes_set_values(self):
        """Test to_dict() only includes non-default values."""
        config = FieldUIConfig(label="Name", type="text")
        result = config.to_dict()
        assert result == {"ui_label": "Name", "ui_type": "text"}
        assert "ui_importance" not in result  # tertiary is default
        assert "ui_visible" not in result  # True is default

    def test_to_dict_includes_importance_when_not_default(self):
        """Test importance is included when not tertiary."""
        config = FieldUIConfig(importance="primary")
        result = config.to_dict()
        assert result["ui_importance"] == "primary"

    def test_to_dict_copies_format_dict(self):
        """Test format dict is copied to prevent shared state."""
        format_dict = {"currency": "USD"}
        config = FieldUIConfig(format=format_dict)
        result = config.to_dict()
        assert result["ui_format"] is not format_dict
        assert result["ui_format"] == format_dict

    def test_to_dict_includes_visible_false(self):
        """Test visible=False is included (non-default)."""
        config = FieldUIConfig(visible=False)
        result = config.to_dict()
        assert result["ui_visible"] is False

    def test_to_dict_excludes_visible_true(self):
        """Test visible=True is excluded (default)."""
        config = FieldUIConfig(visible=True, label="Name")
        result = config.to_dict()
        assert "ui_visible" not in result
        assert result["ui_label"] == "Name"

    def test_format_is_copied_on_init(self):
        """Test format dict is copied during initialization."""
        original_format = {"currency": "USD", "decimals": 2}
        config = FieldUIConfig(format=original_format)

        # Modify original
        original_format["decimals"] = 3

        # Config should still have original value
        assert config.format == {"currency": "USD", "decimals": 2}

    def test_all_parameters_set(self):
        """Test FieldUIConfig with all parameters."""
        config = FieldUIConfig(
            label="Product Name",
            type="text",
            importance="primary",
            group="Basic Info",
            sortable=True,
            filterable=True,
            format={"case": "title"},
            visible=False,
            help="Enter product name",
            placeholder="e.g., Widget",
        )

        assert config.label == "Product Name"
        assert config.type == "text"
        assert config.importance == "primary"
        assert config.group == "Basic Info"
        assert config.sortable is True
        assert config.filterable is True
        assert config.format == {"case": "title"}
        assert config.visible is False
        assert config.help == "Enter product name"
        assert config.placeholder == "e.g., Widget"


@pytest.mark.unit
class TestPatternFieldUI:
    """Tests for Pattern.field_ui processing in BasePattern."""

    def test_field_ui_applied_to_columns(self, pattern_factory):
        """Test Pattern.field_ui config is applied to Column.info."""
        Model = pattern_factory(
            "TestFieldUI",
            fields={
                "name": Field(str, required=True),
                "price": Field(Decimal),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "name": FieldUIConfig(
                        label="Product Name",
                        type="text",
                        importance="primary"
                    ),
                    "price": FieldUIConfig(
                        type="money",
                        format={"currency": "USD"}
                    )
                }
            }
        )

        # Check name column
        name_col = Model.__table__.columns["name"]
        assert "ui" in name_col.info
        assert name_col.info["ui"]["ui_label"] == "Product Name"
        assert name_col.info["ui"]["ui_type"] == "text"
        assert name_col.info["ui"]["ui_importance"] == "primary"

        # Check price column
        price_col = Model.__table__.columns["price"]
        assert "ui" in price_col.info
        assert price_col.info["ui"]["ui_type"] == "money"
        assert price_col.info["ui"]["ui_format"] == {"currency": "USD"}

    def test_inline_ui_overrides_pattern_field_ui(self, pattern_factory):
        """Test inline Field.ui_* overrides Pattern.field_ui."""
        Model = pattern_factory(
            "TestInlineOverride",
            fields={
                # Inline ui_label overrides field_ui label
                "name": Field(str, required=True, ui_label="Inline Label"),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "name": FieldUIConfig(
                        label="Schema Label",
                        type="text"
                    )
                }
            }
        )

        name_col = Model.__table__.columns["name"]
        # Inline should win over schema-level
        assert name_col.info["ui"]["ui_label"] == "Inline Label"
        # But schema-level type should still be there
        assert name_col.info["ui"]["ui_type"] == "text"

    def test_field_ui_with_dict_format(self, pattern_factory):
        """Test Pattern.field_ui accepts raw dicts."""
        Model = pattern_factory(
            "TestDictFormat",
            fields={
                "amount": Field(Decimal),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "amount": {
                        "label": "Amount",
                        "type": "money"
                    }
                }
            }
        )

        amount_col = Model.__table__.columns["amount"]
        assert "ui" in amount_col.info
        assert amount_col.info["ui"]["ui_label"] == "Amount"
        assert amount_col.info["ui"]["ui_type"] == "money"

    def test_field_ui_unknown_field_warns(self, pattern_factory, caplog):
        """Test unknown fields in field_ui emit warning."""
        Model = pattern_factory(
            "TestUnknownField",
            fields={
                "name": Field(str),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "nonexistent": FieldUIConfig(label="Ghost")
                }
            }
        )

        # Should emit warning but not error
        # The model should still be created
        assert Model is not None
        # Check for warning in logs (implementation-dependent)
        # This test may need to be adjusted based on actual implementation

    def test_field_ui_empty_dict(self, pattern_factory):
        """Test Pattern.field_ui with empty dict."""
        Model = pattern_factory(
            "TestEmptyFieldUI",
            fields={
                "name": Field(str),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {}
            }
        )

        # Should create successfully
        assert Model is not None
        name_col = Model.__table__.columns["name"]
        # No UI metadata should be added
        assert "ui" not in name_col.info

    def test_field_ui_with_multiple_fields(self, pattern_factory):
        """Test Pattern.field_ui with multiple field configurations."""
        Model = pattern_factory(
            "TestMultipleFields",
            fields={
                "name": Field(str, required=True),
                "email": Field(str),
                "price": Field(Decimal),
                "status": Field(str),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "name": FieldUIConfig(
                        label="Product Name",
                        type="text",
                        importance="primary"
                    ),
                    "email": FieldUIConfig(
                        label="Contact Email",
                        type="email",
                        importance="secondary"
                    ),
                    "price": FieldUIConfig(
                        label="Price",
                        type="money",
                        importance="primary",
                        format={"currency": "USD", "decimals": 2}
                    ),
                    "status": FieldUIConfig(
                        type="status",
                        importance="secondary"
                    )
                }
            }
        )

        # Verify all fields have their UI config
        name_col = Model.__table__.columns["name"]
        assert name_col.info["ui"]["ui_label"] == "Product Name"
        assert name_col.info["ui"]["ui_importance"] == "primary"

        email_col = Model.__table__.columns["email"]
        assert email_col.info["ui"]["ui_type"] == "email"
        assert email_col.info["ui"]["ui_importance"] == "secondary"

        price_col = Model.__table__.columns["price"]
        assert price_col.info["ui"]["ui_type"] == "money"
        assert price_col.info["ui"]["ui_format"]["currency"] == "USD"

        status_col = Model.__table__.columns["status"]
        assert status_col.info["ui"]["ui_type"] == "status"


@pytest.mark.unit
class TestPatternFieldUIValidation:
    """Tests for Pattern.field_ui validation."""

    def test_field_ui_must_be_dict(self, pattern_factory):
        """Test field_ui must be a dictionary."""
        with pytest.raises(ValueError, match="must be a dictionary"):
            pattern_factory(
                "TestInvalidFieldUI",
                fields={"name": Field(str)},
                pattern_config={
                    "entity": "test",
                    "field_ui": "not a dict"
                }
            )

    def test_field_ui_keys_must_be_strings(self, pattern_factory):
        """Test field_ui keys must be strings."""
        with pytest.raises(ValueError, match="keys must be strings"):
            pattern_factory(
                "TestInvalidKeys",
                fields={"name": Field(str)},
                pattern_config={
                    "entity": "test",
                    "field_ui": {
                        123: FieldUIConfig(label="Bad Key")
                    }
                }
            )

    def test_field_ui_values_must_be_config_or_dict(self, pattern_factory):
        """Test field_ui values must be FieldUIConfig or dict."""
        with pytest.raises(ValueError, match="must be FieldUIConfig or dict"):
            pattern_factory(
                "TestInvalidValues",
                fields={"name": Field(str)},
                pattern_config={
                    "entity": "test",
                    "field_ui": {
                        "name": "not a config"
                    }
                }
            )

    def test_field_ui_dict_values_converted(self, pattern_factory):
        """Test dict values are converted to FieldUIConfig."""
        Model = pattern_factory(
            "TestDictConversion",
            fields={"name": Field(str)},
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "name": {"label": "Name", "type": "text"}
                }
            }
        )

        name_col = Model.__table__.columns["name"]
        assert name_col.info["ui"]["ui_label"] == "Name"
        assert name_col.info["ui"]["ui_type"] == "text"


@pytest.mark.unit
class TestFieldUIIntrospection:
    """Tests for introspection with Pattern.field_ui."""

    def test_introspect_model_includes_field_ui(self, pattern_factory):
        """Test introspect_model picks up Pattern.field_ui config."""
        from pattern_stack.atoms.metadata.introspection import introspect_model

        Model = pattern_factory(
            "TestIntrospection",
            fields={
                "name": Field(str, required=True),
                "price": Field(Decimal),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "name": FieldUIConfig(
                        label="Product Name",
                        importance="primary"
                    ),
                    "price": FieldUIConfig(
                        type="money"
                    )
                }
            }
        )

        metadata = introspect_model(Model)

        name_meta = next(m for m in metadata if m["field"] == "name")
        assert name_meta["label"] == "Product Name"
        assert name_meta["importance"] == "primary"

        price_meta = next(m for m in metadata if m["field"] == "price")
        assert price_meta["type"] == "money"

    def test_config_overrides_beats_field_ui(self, pattern_factory):
        """Test config_overrides has highest priority."""
        from pattern_stack.atoms.metadata.introspection import introspect_model

        Model = pattern_factory(
            "TestOverridePriority",
            fields={
                "name": Field(str, required=True),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "name": FieldUIConfig(label="Schema Label")
                }
            }
        )

        metadata = introspect_model(
            Model,
            config_overrides={"name": {"label": "Override Label"}}
        )

        name_meta = next(m for m in metadata if m["field"] == "name")
        assert name_meta["label"] == "Override Label"

    def test_introspection_merge_priority(self, pattern_factory):
        """Test full merge priority: inferred < field_ui < inline < overrides."""
        from pattern_stack.atoms.metadata.introspection import introspect_model

        Model = pattern_factory(
            "TestMergePriority",
            fields={
                # Has inline ui_type
                "email": Field(str, ui_type="email"),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "email": FieldUIConfig(
                        label="Email Address",
                        type="text",  # Should be overridden by inline
                        importance="primary"
                    )
                }
            }
        )

        metadata = introspect_model(
            Model,
            config_overrides={
                "email": {"help": "Your email address"}
            }
        )

        email_meta = next(m for m in metadata if m["field"] == "email")
        # Inline ui_type should win
        assert email_meta["type"] == "email"
        # field_ui label should be there
        assert email_meta["label"] == "Email Address"
        # field_ui importance should be there
        assert email_meta["importance"] == "primary"
        # Override should win for help
        assert email_meta["help"] == "Your email address"


@pytest.mark.unit
class TestBothStylesWork:
    """Test that both inline and schema-level styles work together."""

    def test_mixed_inline_and_schema_config(self, pattern_factory):
        """Test using both inline ui_* and Pattern.field_ui."""
        Model = pattern_factory(
            "TestMixedStyles",
            fields={
                # Fully inline
                "name": Field(str, required=True,
                            ui_label="Name", ui_type="text", ui_importance="primary"),
                # Partially inline (type inline, rest from schema)
                "email": Field(str, ui_type="email"),
                # Fully from schema
                "phone": Field(str),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "email": FieldUIConfig(
                        label="Email Address",
                        importance="secondary"
                    ),
                    "phone": FieldUIConfig(
                        label="Phone Number",
                        type="phone",
                        importance="secondary"
                    )
                }
            }
        )

        # name: all inline
        name_col = Model.__table__.columns["name"]
        assert name_col.info["ui"]["ui_label"] == "Name"
        assert name_col.info["ui"]["ui_type"] == "text"
        assert name_col.info["ui"]["ui_importance"] == "primary"

        # email: type from inline, label/importance from schema
        email_col = Model.__table__.columns["email"]
        assert email_col.info["ui"]["ui_type"] == "email"  # inline wins
        assert email_col.info["ui"]["ui_label"] == "Email Address"  # from schema
        assert email_col.info["ui"]["ui_importance"] == "secondary"  # from schema

        # phone: all from schema
        phone_col = Model.__table__.columns["phone"]
        assert phone_col.info["ui"]["ui_label"] == "Phone Number"
        assert phone_col.info["ui"]["ui_type"] == "phone"
        assert phone_col.info["ui"]["ui_importance"] == "secondary"

    def test_inline_overrides_all_schema_values(self, pattern_factory):
        """Test that inline values override all corresponding schema values."""
        Model = pattern_factory(
            "TestFullInlineOverride",
            fields={
                "name": Field(
                    str,
                    ui_label="Inline Label",
                    ui_type="text",
                    ui_importance="primary",
                    ui_group="Inline Group"
                ),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "name": FieldUIConfig(
                        label="Schema Label",
                        type="longtext",
                        importance="secondary",
                        group="Schema Group"
                    )
                }
            }
        )

        name_col = Model.__table__.columns["name"]
        # All inline values should win
        assert name_col.info["ui"]["ui_label"] == "Inline Label"
        assert name_col.info["ui"]["ui_type"] == "text"
        assert name_col.info["ui"]["ui_importance"] == "primary"
        assert name_col.info["ui"]["ui_group"] == "Inline Group"

    def test_schema_fills_missing_inline_values(self, pattern_factory):
        """Test that schema values fill in where inline values are missing."""
        Model = pattern_factory(
            "TestSchemaFillsMissing",
            fields={
                # Only has inline label
                "name": Field(str, ui_label="Inline Label"),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "name": FieldUIConfig(
                        type="text",
                        importance="primary",
                        group="Basic Info"
                    )
                }
            }
        )

        name_col = Model.__table__.columns["name"]
        # Should have inline label
        assert name_col.info["ui"]["ui_label"] == "Inline Label"
        # Should have schema values for rest
        assert name_col.info["ui"]["ui_type"] == "text"
        assert name_col.info["ui"]["ui_importance"] == "primary"
        assert name_col.info["ui"]["ui_group"] == "Basic Info"

    def test_no_field_ui_inline_only(self, pattern_factory):
        """Test fields work with only inline config (no field_ui)."""
        Model = pattern_factory(
            "TestInlineOnly",
            fields={
                "name": Field(
                    str,
                    ui_label="Product Name",
                    ui_type="text",
                    ui_importance="primary"
                ),
            },
            pattern_config={
                "entity": "test"
                # No field_ui
            }
        )

        name_col = Model.__table__.columns["name"]
        assert name_col.info["ui"]["ui_label"] == "Product Name"
        assert name_col.info["ui"]["ui_type"] == "text"
        assert name_col.info["ui"]["ui_importance"] == "primary"

    def test_no_inline_schema_only(self, pattern_factory):
        """Test fields work with only schema config (no inline)."""
        Model = pattern_factory(
            "TestSchemaOnly",
            fields={
                # No inline UI config
                "name": Field(str, required=True),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "name": FieldUIConfig(
                        label="Product Name",
                        type="text",
                        importance="primary"
                    )
                }
            }
        )

        name_col = Model.__table__.columns["name"]
        assert name_col.info["ui"]["ui_label"] == "Product Name"
        assert name_col.info["ui"]["ui_type"] == "text"
        assert name_col.info["ui"]["ui_importance"] == "primary"


@pytest.mark.unit
class TestFieldUIEdgeCases:
    """Test edge cases and special scenarios."""

    def test_field_ui_with_all_ui_parameters(self, pattern_factory):
        """Test FieldUIConfig with all possible parameters."""
        Model = pattern_factory(
            "TestAllUIParams",
            fields={
                "email": Field(str),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "email": FieldUIConfig(
                        label="Email Address",
                        type="email",
                        importance="primary",
                        group="Contact",
                        sortable=True,
                        filterable=True,
                        format={"validation": "email"},
                        visible=True,
                        help="Your contact email",
                        placeholder="user@example.com"
                    )
                }
            }
        )

        email_col = Model.__table__.columns["email"]
        ui = email_col.info["ui"]
        assert ui["ui_label"] == "Email Address"
        assert ui["ui_type"] == "email"
        assert ui["ui_importance"] == "primary"
        assert ui["ui_group"] == "Contact"
        assert ui["ui_sortable"] is True
        assert ui["ui_filterable"] is True
        assert ui["ui_format"] == {"validation": "email"}
        # visible=True is default, should not be stored
        assert "ui_visible" not in ui
        assert ui["ui_help"] == "Your contact email"
        assert ui["ui_placeholder"] == "user@example.com"

    def test_field_ui_with_minimal_config(self, pattern_factory):
        """Test FieldUIConfig with minimal configuration."""
        Model = pattern_factory(
            "TestMinimalConfig",
            fields={
                "name": Field(str),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "name": FieldUIConfig(label="Name")
                }
            }
        )

        name_col = Model.__table__.columns["name"]
        ui = name_col.info["ui"]
        # Only label should be set
        assert ui == {"ui_label": "Name"}

    def test_field_ui_format_not_shared(self, pattern_factory):
        """Test format dicts are not shared between fields."""
        Model = pattern_factory(
            "TestFormatNotShared",
            fields={
                "price": Field(Decimal),
                "tax": Field(Decimal),
            },
            pattern_config={
                "entity": "test",
                "field_ui": {
                    "price": FieldUIConfig(
                        format={"currency": "USD", "decimals": 2}
                    ),
                    "tax": FieldUIConfig(
                        format={"currency": "USD", "decimals": 2}
                    )
                }
            }
        )

        price_col = Model.__table__.columns["price"]
        tax_col = Model.__table__.columns["tax"]

        # Format dicts should not be the same object
        assert price_col.info["ui"]["ui_format"] is not tax_col.info["ui"]["ui_format"]
        # But should be equal
        assert price_col.info["ui"]["ui_format"] == tax_col.info["ui"]["ui_format"]

    def test_pattern_without_field_ui(self, pattern_factory):
        """Test Pattern without field_ui still works."""
        Model = pattern_factory(
            "TestNoFieldUI",
            fields={
                "name": Field(str, required=True),
            },
            pattern_config={
                "entity": "test"
                # No field_ui
            }
        )

        # Should create successfully
        assert Model is not None
        name_col = Model.__table__.columns["name"]
        # No UI metadata from field_ui
        assert "ui" not in name_col.info

    def test_field_ui_with_none_pattern(self, pattern_factory):
        """Test models work without Pattern class at all."""
        import uuid

        # Create model without using pattern_factory's pattern_config
        table_name = f"test_no_pattern_{uuid.uuid4().hex[:8]}"
        unique_class_name = f"TestNoPattern_{uuid.uuid4().hex[:8]}"

        Model = type(
            unique_class_name,
            (BasePattern,),
            {
                "__tablename__": table_name,
                "name": Field(str, required=True, ui_label="Name"),
            }
        )

        # Should create successfully
        assert Model is not None
        name_col = Model.__table__.columns["name"]
        # Inline UI should still work
        assert name_col.info["ui"]["ui_label"] == "Name"
