"""Extensible fields system for Pattern Stack.

This module provides a framework-level capability for dynamic custom fields,
enabling any Pattern Stack model to support custom fields from multiple sources:

- **Organization fields**: Admin-defined fields for all users in an org
- **User fields**: Personal custom fields per user
- **External fields**: Synced from integrations (Salesforce, HubSpot, etc.)

Key Components:
    - Types: FieldType, SourceType, SyncDirection, ConflictResolution
    - Validators: validate_field_value, FieldValidationError
    - Schemas: FieldDefinitionCreate, FieldDefinitionResponse, etc.
    - Models: FieldDefinition, ExternalFieldMapping (see models.py)
    - Mixins: ExtensibleFieldsMixin (see mixins.py)
    - Services: FieldRegistry, ExternalSyncService (see registry.py, sync.py)

Example:
    >>> from pattern_stack.atoms.fields import (
    ...     FieldType,
    ...     SourceType,
    ...     validate_field_value,
    ...     FieldValidationError,
    ... )
    >>>
    >>> # Validate a custom field value
    >>> value = validate_field_value(
    ...     "region",
    ...     "West",
    ...     FieldType.SELECT,
    ...     choices=["West", "East", "Central"],
    ... )

For full documentation, see docs/EXTENSIBLE_FIELDS.md
"""

from pattern_stack.atoms.fields.schemas import (
    ExtendedColumnMetadataResponse,
    ExternalFieldMappingCreate,
    ExternalFieldMappingResponse,
    FieldDefinitionCreate,
    FieldDefinitionResponse,
    FieldDefinitionUpdate,
    FieldValueUpdate,
)
from pattern_stack.atoms.fields.types import (
    ConflictResolution,
    FieldType,
    FixedFieldSync,
    SourceType,
    SyncDirection,
)
from pattern_stack.atoms.fields.validators import (
    FieldValidationError,
    validate_field_value,
)

__all__ = [
    "ConflictResolution",
    "ExtendedColumnMetadataResponse",
    "ExternalFieldMappingCreate",
    "ExternalFieldMappingResponse",
    "FieldDefinitionCreate",
    "FieldDefinitionResponse",
    "FieldDefinitionUpdate",
    "FieldType",
    "FieldValidationError",
    "FieldValueUpdate",
    "FixedFieldSync",
    "SourceType",
    "SyncDirection",
    "validate_field_value",
]
