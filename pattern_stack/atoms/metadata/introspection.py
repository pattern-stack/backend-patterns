"""Model introspection utilities for extracting UI metadata.

This module provides utilities to automatically generate column metadata from
Pattern Stack model Field definitions. It handles:
- Introspecting models to extract field information (including inherited fields)
- Extracting ui_* metadata from Field definitions
- Loading ui_config.py files dynamically from features
- Merging metadata with clear priority: ui_config > Field.ui_* > inferred

Merge Priority:
    1. Inferred metadata (lowest priority) - Auto-generated from field types/names
    2. Field.ui_* attributes (medium priority) - Explicit metadata on Field instances
    3. ui_config overrides (highest priority) - Feature-specific configuration files

Example:
    >>> from pattern_stack.atoms.metadata import introspect_model
    >>> from myapp.features.accounts.models import Account
    >>>
    >>> # Introspect with config overrides
    >>> metadata = introspect_model(
    ...     Account,
    ...     config_overrides={"email": {"ui_importance": "critical"}},
    ...     view="list"
    ... )
    >>>
    >>> # Each item in metadata is a dict with field metadata
    >>> metadata[0]["field"]  # "id"
    >>> metadata[0]["label"]  # "ID"
    >>> metadata[0]["type"]  # "uuid"
"""

from __future__ import annotations

import contextlib
import copy
import importlib
import importlib.util
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from functools import lru_cache
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import inspect as sa_inspect  # noqa: F401 - Will be used in Phase 2
from sqlalchemy.orm import ColumnProperty  # noqa: F401 - Will be used in Phase 2

from pattern_stack.atoms.patterns.fields import (
    Field,
)
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from pattern_stack.atoms.patterns.base import BasePattern

logger = get_logger(__name__)

# Default columns to exclude from metadata introspection
# These are typically internal storage columns from ExtensibleFieldsMixin
# that should not be exposed as individual fields in the UI
DEFAULT_METADATA_EXCLUDE: frozenset[str] = frozenset(
    {
        "org_fields",
        "user_fields",
        "external_fields",
        "external_ids",
    }
)


def _to_title_case(field_name: str) -> str:
    """Convert snake_case to Title Case for display labels.

    Handles special cases for common abbreviations and acronyms.

    Examples:
        >>> _to_title_case("account_name")
        'Account Name'
        >>> _to_title_case("id")
        'ID'
        >>> _to_title_case("acv")
        'ACV'
        >>> _to_title_case("created_at")
        'Created At'

    Args:
        field_name: Snake case string

    Returns:
        Title case string with special handling for abbreviations
    """
    # Special cases for common abbreviations and acronyms
    special_cases = {
        "id": "ID",
        "acv": "ACV",
        "ltv": "LTV",
        "mrr": "MRR",
        "arr": "ARR",
        "url": "URL",
        "api": "API",
        "ui": "UI",
        "uuid": "UUID",
    }

    parts = field_name.split("_")
    result = []
    for part in parts:
        if part.lower() in special_cases:
            result.append(special_cases[part.lower()])
        else:
            result.append(part.capitalize())
    return " ".join(result)


def _infer_semantic_type(field_info: Any, field_name: str) -> str:
    """Infer semantic UI type from field type and name.

    Maps Python types to semantic UI types and uses field name
    heuristics for special cases.

    Args:
        field_info: Field instance or Column object
        field_name: Name of the field

    Returns:
        UIType string (text, number, money, date, datetime, etc.)
    """
    # Get Python type from Field or Column
    python_type: type[Any] | None = None
    if hasattr(field_info, "field_type"):
        # Field instance
        python_type = field_info.field_type
    elif hasattr(field_info, "type") and hasattr(field_info.type, "python_type"):
        # SQLAlchemy Column
        with contextlib.suppress(AttributeError, NotImplementedError):
            python_type = field_info.type.python_type

    if python_type is None:
        return "text"  # Default fallback

    # Direct type mappings
    type_map = {
        str: "text",
        int: "number",
        float: "number",
        bool: "boolean",
        datetime: "datetime",
        date: "date",
        UUID: "uuid",
    }

    # Check for Decimal (special handling for money)
    if python_type == Decimal or (
        hasattr(python_type, "__name__") and python_type.__name__ == "Decimal"
    ):
        # Heuristic: if field name contains money-related keywords
        money_keywords = [
            "price",
            "cost",
            "value",
            "amount",
            "revenue",
            "acv",
            "ltv",
            "mrr",
        ]
        if any(keyword in field_name.lower() for keyword in money_keywords):
            return "money"
        return "number"

    # Check for string subtype heuristics
    if python_type is str:
        name_lower = field_name.lower()
        if "email" in name_lower:
            return "email"
        if "url" in name_lower or "website" in name_lower:
            return "url"
        if "phone" in name_lower:
            return "phone"
        # Check if it's a long text field
        if (
            hasattr(field_info, "max_length")
            and field_info.max_length
            and field_info.max_length > 500
        ):
            return "longtext"

    # Check for choices (badge - display as hash-colored chip)
    if hasattr(field_info, "choices") and field_info.choices:
        return "badge"

    # Fallback to direct mapping or default
    return type_map.get(python_type, "text")


def _extract_ui_metadata(field_info: Any) -> dict[str, Any]:
    """Extract ui_* metadata attributes from Field instance or Column.info.

    For Field instances, extracts ui_* attributes directly.
    For SQLAlchemy Columns, extracts from column.info["ui"].
    Strips the 'ui_' prefix from attribute names.

    Args:
        field_info: Field instance or SQLAlchemy Column with ui metadata

    Returns:
        Dict of metadata with ui_ prefix removed
    """
    metadata = {}

    # Map ui_* attribute names to ColumnMetadata field names
    # Most strip 'ui_' prefix, but ui_help maps to 'description'
    key_mapping = {"ui_help": "description", "help": "description"}

    # Check if this is a SQLAlchemy Column with ui metadata in info
    if hasattr(field_info, "info") and isinstance(field_info.info, dict):
        ui_info = field_info.info.get("ui", {})
        if ui_info:
            # Extract from column.info["ui"] and strip ui_ prefix
            for key, value in ui_info.items():
                if key.startswith("ui_"):
                    # Strip 'ui_' prefix, apply mapping
                    stripped_key = key[3:]
                    final_key = key_mapping.get(key, stripped_key)
                    metadata[final_key] = value
                else:
                    # Already without prefix, apply mapping if needed
                    final_key = key_mapping.get(key, key)
                    metadata[final_key] = value
            return metadata

    # Otherwise, extract from Field instance attributes
    ui_attributes = [
        "ui_label",
        "ui_type",
        "ui_importance",
        "ui_group",
        "ui_sortable",
        "ui_filterable",
        "ui_format",
        "ui_visible",
        "ui_help",
        "ui_placeholder",
    ]

    # Extract each attribute if it exists and is not None
    # Uses key_mapping defined above for ui_help -> description
    for attr_name in ui_attributes:
        if hasattr(field_info, attr_name):
            attr_value = getattr(field_info, attr_name, None)
            if attr_value is not None:
                # Use mapping if exists, otherwise strip 'ui_' prefix
                key = key_mapping.get(attr_name, attr_name[3:])
                metadata[key] = attr_value

    return metadata


def _infer_from_field(field_name: str, field_info: Any) -> dict[str, Any]:
    """Infer metadata from field when not explicitly provided.

    Args:
        field_name: Name of the field
        field_info: Field instance or Column object

    Returns:
        Dict of inferred metadata
    """
    metadata: dict[str, Any] = {}

    # Field name
    metadata["field"] = field_name

    # Infer label from field name
    metadata["label"] = _to_title_case(field_name)

    # Infer semantic type
    metadata["type"] = _infer_semantic_type(field_info, field_name)

    # Default importance
    metadata["importance"] = "tertiary"

    # Infer sortable/filterable from index
    if hasattr(field_info, "index"):
        metadata["sortable"] = bool(field_info.index)
        metadata["filterable"] = bool(field_info.index)
    else:
        metadata["sortable"] = False
        metadata["filterable"] = False

    # Infer required from field
    if hasattr(field_info, "required"):
        metadata["required"] = bool(field_info.required)
    elif hasattr(field_info, "nullable"):
        metadata["required"] = not bool(field_info.nullable)
    else:
        metadata["required"] = False

    # Infer help text from description (Field) or comment (Column)
    help_text = None
    if hasattr(field_info, "description") and field_info.description:
        # Field instance has description
        help_text = field_info.description
    elif hasattr(field_info, "comment") and field_info.comment:
        # SQLAlchemy Column has comment
        help_text = field_info.comment

    # Only add description if we found actual text (not column name)
    if help_text and help_text != field_name:
        metadata["description"] = help_text

    # Extract choices as options
    if hasattr(field_info, "choices") and field_info.choices:
        metadata["options"] = list(field_info.choices)

    # Extract Enum values as options
    if hasattr(field_info, "field_type"):
        field_type = field_info.field_type
        if isinstance(field_type, type) and issubclass(field_type, Enum):
            metadata["options"] = [e.value for e in field_type]

    # Default visibility
    metadata["visible"] = True

    # Not computed (real field)
    metadata["computed"] = False

    return metadata


@lru_cache(maxsize=128)
def _get_all_fields(model_class: type[BasePattern]) -> dict[str, Any]:
    """Get all fields from model class including inherited fields.

    Walks the MRO (Method Resolution Order) to collect fields from
    all parent classes.

    This function is cached to avoid repeated introspection of the
    same model classes, which can be expensive for models with many
    inherited fields.

    Args:
        model_class: Model class to introspect

    Returns:
        Dict mapping field_name -> field_info (Field instance or Column)
    """
    fields: dict[str, Any] = {}

    # Walk the MRO to get all fields
    for cls in model_class.__mro__:
        if cls is object:
            break

        # Get Field instances from class dict
        for attr_name, attr_value in cls.__dict__.items():
            if isinstance(attr_value, Field) and attr_name not in fields:
                # Only add if not already present (child overrides parent)
                fields[attr_name] = attr_value

    # Also check SQLAlchemy table columns
    if hasattr(model_class, "__table__"):
        for column_name, column_obj in model_class.__table__.columns.items():
            if column_name not in fields:
                # Store the column object
                fields[column_name] = column_obj

    return fields


def load_ui_config(feature_name: str, view: str = "list") -> dict[str, Any]:
    """Dynamically load ui_config.py from a feature.

    Attempts to import app.features.{feature_name}.ui_config and load
    view-specific overrides.

    This function uses an internal cache for performance, but returns
    a deep copy to prevent callers from mutating the cached data.

    Args:
        feature_name: Name of the feature (e.g., "accounts")
        view: View type (list, detail, form)

    Returns:
        Dict of config overrides, or empty dict if config doesn't exist
    """
    # Return a deep copy to prevent mutation of cached data
    return copy.deepcopy(_load_ui_config_cached(feature_name, view))


@lru_cache(maxsize=128)
def _load_ui_config_cached(feature_name: str, view: str = "list") -> dict[str, Any]:
    """Internal cached implementation of load_ui_config.

    Do not call directly - use load_ui_config() which returns a copy.
    """
    module_path = f"app.features.{feature_name}.ui_config"

    try:
        # Check if module exists
        spec = importlib.util.find_spec(module_path)
        if spec is None:
            logger.debug(
                f"No ui_config module found for feature '{feature_name}' at {module_path}"
            )
            return {}

        # Import the module
        config_module = importlib.import_module(module_path)

        # Try view-specific config first
        view_config_name = f"{view.upper()}_VIEW_OVERRIDES"
        if hasattr(config_module, view_config_name):
            result: dict[str, Any] = getattr(config_module, view_config_name)
            logger.debug(
                f"Loaded {view_config_name} from {module_path} for feature '{feature_name}'"
            )
            return result

        # Fallback to COLUMN_OVERRIDES
        if hasattr(config_module, "COLUMN_OVERRIDES"):
            result_col: dict[str, Any] = config_module.COLUMN_OVERRIDES
            logger.debug(
                f"Loaded COLUMN_OVERRIDES from {module_path} for feature '{feature_name}'"
            )
            return result_col

        logger.debug(
            f"ui_config module found at {module_path} but no config attributes present"
        )
        return {}

    except (ImportError, ModuleNotFoundError) as e:
        # Config doesn't exist, return empty dict
        logger.debug(f"Could not import ui_config for feature '{feature_name}': {e}")
        return {}
    except Exception as e:
        # Unexpected error - log as warning since this might indicate a problem
        logger.warning(
            f"Unexpected error loading ui_config for feature '{feature_name}': {e}"
        )
        return {}


def _get_metadata_exclude(model_class: type[BasePattern]) -> frozenset[str]:
    """Get the set of fields to exclude from metadata introspection.

    Checks for Pattern.metadata_exclude on the model class, falling back
    to DEFAULT_METADATA_EXCLUDE.

    Args:
        model_class: Model class to check for metadata exclusions

    Returns:
        Frozenset of field names to exclude from metadata
    """
    # Check for Pattern.metadata_exclude configuration
    if hasattr(model_class, "Pattern"):
        pattern_config = model_class.Pattern
        if hasattr(pattern_config, "metadata_exclude"):
            custom_exclude = pattern_config.metadata_exclude
            if custom_exclude is not None:
                # Support both list and set
                return frozenset(custom_exclude)

    # Fall back to default exclusions
    return DEFAULT_METADATA_EXCLUDE


def introspect_model(
    model_class: type[BasePattern],
    config_overrides: dict[str, Any] | None = None,
    view: str = "list",
    exclude_columns: set[str] | frozenset[str] | None = None,
) -> list[dict[str, Any]]:
    """Introspect model and generate column metadata.

    Implements merge priority: config_overrides > Field.ui_* > inferred

    Args:
        model_class: Model class to introspect
        config_overrides: Optional config overrides (highest priority)
        view: View type for context
        exclude_columns: Optional set of column names to exclude from
            introspection. If None, uses Pattern.metadata_exclude from
            the model class or DEFAULT_METADATA_EXCLUDE.

    Returns:
        List of column metadata dicts, each with a 'source' field set to 'system'
    """
    if config_overrides is None:
        config_overrides = {}

    # Get exclusion list - use provided, or get from model/default
    if exclude_columns is None:
        exclude_columns = _get_metadata_exclude(model_class)
    else:
        exclude_columns = frozenset(exclude_columns)

    columns = []

    # Get all fields from model
    all_fields = _get_all_fields(model_class)

    # Process each field
    for field_name, field_info in all_fields.items():
        # Skip excluded columns (e.g., storage columns from ExtensibleFieldsMixin)
        if field_name in exclude_columns:
            continue

        # Step 1: Infer metadata (lowest priority)
        metadata = _infer_from_field(field_name, field_info)

        # Step 2: Override with Field.ui_* attributes (medium priority)
        ui_metadata = _extract_ui_metadata(field_info)
        metadata.update(ui_metadata)

        # Step 3: Override with config (highest priority)
        if field_name in config_overrides:
            field_config = config_overrides[field_name]
            metadata.update(field_config)

        # Add source annotation for system fields
        metadata["source"] = "system"

        columns.append(metadata)

    # Handle computed fields (in config but not in model)
    for field_name, field_config in config_overrides.items():
        if field_config.get("computed", False) and not any(
            c["field"] == field_name for c in columns
        ):
            # Add computed field
            computed_metadata: dict[str, Any] = {
                "field": field_name,
                "label": field_config.get("label", _to_title_case(field_name)),
                "type": field_config.get("type", "text"),
                "importance": field_config.get("importance", "tertiary"),
                "computed": True,
                "visible": field_config.get("visible", True),
                "sortable": field_config.get("sortable", False),
                "filterable": field_config.get("filterable", False),
                "required": False,
                "source": "system",  # Computed fields are also system fields
            }
            # Merge all config
            computed_metadata.update(field_config)
            columns.append(computed_metadata)

    return columns
