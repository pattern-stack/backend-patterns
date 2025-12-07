"""Base schema with UI configuration support for Pattern Stack.

Provides UISchemaBase for Pydantic schemas that need to define
field-level UI metadata, similar to Pattern.field_ui on models.

Example:
    from pattern_stack.atoms.patterns.schemas import UISchemaBase
    from pattern_stack.atoms.patterns import FieldUIConfig

    class ProductResponse(UISchemaBase):
        name: str
        price: Decimal
        status: str

        class Config:
            field_ui = {
                "name": FieldUIConfig(
                    label="Product Name",
                    type="text",
                    importance="primary"
                ),
                "price": FieldUIConfig(
                    type="money",
                    format={"currency": "USD", "decimals": 2}
                ),
                "status": FieldUIConfig(
                    type="status",
                    importance="secondary"
                )
            }
"""

from typing import Any, ClassVar

from pydantic import BaseModel

from pattern_stack.atoms.patterns.ui_config import FieldUIConfig


class UISchemaBase(BaseModel):
    """Base schema class with field_ui configuration support.

    Inherit from this class to define UI metadata for schema fields
    in a centralized Config.field_ui dictionary.

    The field_ui config is accessible via the get_field_ui() class method,
    which returns UI metadata for all fields or a specific field.

    Example:
        class AccountResponse(UISchemaBase):
            name: str
            email: str
            status: str

            class Config:
                field_ui = {
                    "name": FieldUIConfig(label="Account Name", importance="primary"),
                    "email": FieldUIConfig(type="email", importance="primary"),
                    "status": FieldUIConfig(type="status")
                }

        # Get all field UI config
        ui_config = AccountResponse.get_field_ui()

        # Get specific field
        name_ui = AccountResponse.get_field_ui("name")
    """

    # Allow subclasses to define field_ui in Config
    _field_ui: ClassVar[dict[str, FieldUIConfig | dict[str, Any]]] = {}

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Process field_ui from Config when subclass is created."""
        super().__init_subclass__(**kwargs)

        # Extract field_ui from Config if present
        if hasattr(cls, "Config") and hasattr(cls.Config, "field_ui"):
            cls._field_ui = cls.Config.field_ui
        elif hasattr(cls, "model_config") and isinstance(cls.model_config, dict):
            # Support Pydantic v2 style model_config dict
            field_ui_value = cls.model_config.get("field_ui")
            if isinstance(field_ui_value, dict):
                cls._field_ui = field_ui_value
            else:
                cls._field_ui = {}
        else:
            # Inherit from parent or default to empty
            cls._field_ui = getattr(cls, "_field_ui", {})

    @classmethod
    def get_field_ui(cls, field_name: str | None = None) -> dict[str, Any]:
        """Get UI configuration for schema fields.

        Args:
            field_name: Optional specific field to get config for.
                       If None, returns config for all fields.

        Returns:
            Dict of field UI configuration. If field_name is provided,
            returns that field's config (or empty dict if not found).
            If field_name is None, returns dict of all field configs.

        Example:
            # Get all
            all_ui = MySchema.get_field_ui()
            # {"name": {"ui_label": "Name", ...}, "email": {...}}

            # Get one
            name_ui = MySchema.get_field_ui("name")
            # {"ui_label": "Name", "ui_type": "text", ...}
        """
        if field_name is not None:
            # Get specific field config
            config = cls._field_ui.get(field_name)
            if config is None:
                return {}
            if isinstance(config, FieldUIConfig):
                return config.to_dict()
            # Must be dict since _field_ui is dict[str, FieldUIConfig | dict[str, Any]]
            # Normalize dict keys to have ui_ prefix
            return {
                f"ui_{k}" if not k.startswith("ui_") else k: v
                for k, v in config.items()
            }

        # Get all field configs
        result: dict[str, Any] = {}
        for name, config in cls._field_ui.items():
            if isinstance(config, FieldUIConfig):
                result[name] = config.to_dict()
            elif isinstance(config, dict):
                result[name] = {
                    f"ui_{k}" if not k.startswith("ui_") else k: v
                    for k, v in config.items()
                }
        return result

    @classmethod
    def get_field_ui_config(cls, field_name: str) -> FieldUIConfig | None:
        """Get the raw FieldUIConfig for a field.

        Args:
            field_name: Field name to get config for.

        Returns:
            FieldUIConfig instance if defined, None otherwise.
            If field was defined with a dict, converts to FieldUIConfig.
        """
        config = cls._field_ui.get(field_name)
        if config is None:
            return None
        if isinstance(config, FieldUIConfig):
            return config
        # Must be dict since _field_ui is dict[str, FieldUIConfig | dict[str, Any]]
        # Convert dict to FieldUIConfig
        return FieldUIConfig(
            label=config.get("label"),
            type=config.get("type"),
            importance=config.get("importance", "tertiary"),
            group=config.get("group"),
            sortable=config.get("sortable"),
            filterable=config.get("filterable"),
            format=config.get("format"),
            visible=config.get("visible", True),
            help=config.get("help"),
            placeholder=config.get("placeholder"),
        )
