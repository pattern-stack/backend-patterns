"""Metadata subsystem for dynamic UI generation.

This subsystem provides Pydantic schemas for representing column/field metadata
that enable frontends to dynamically render tables, forms, and detail views.
"""

from pattern_stack.atoms.metadata.introspection import (
    DEFAULT_METADATA_EXCLUDE,
    introspect_model,
    load_ui_config,
)
from pattern_stack.atoms.metadata.schemas import (
    ColumnMetadata,
    ColumnMetadataResponse,
    FieldGroupMetadata,
    UIImportance,
    UIType,
)

__all__ = [
    "DEFAULT_METADATA_EXCLUDE",
    "ColumnMetadata",
    "ColumnMetadataResponse",
    "FieldGroupMetadata",
    "UIImportance",
    "UIType",
    "introspect_model",
    "load_ui_config",
]
