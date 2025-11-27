"""Pydantic schemas for field definition API.

This module defines the request/response schemas for the extensible fields API,
including field definition CRUD operations and metadata responses.

Key Schemas:
    - FieldDefinitionCreate: Create a new field definition
    - FieldDefinitionUpdate: Update an existing field definition
    - FieldDefinitionResponse: API response for field definitions
    - FieldValueUpdate: Update custom field values on an entity
    - ExtendedColumnMetadataResponse: Extended metadata with custom fields
    - UIMetadataSchema: Validated schema for ui_metadata field
    - SemanticImportance: Importance levels matching Field() ui_importance
"""

from __future__ import annotations

import keyword
from enum import Enum
from typing import Any
from uuid import UUID  # noqa: TC003 - Required at runtime for Pydantic

from pydantic import BaseModel, ConfigDict, Field, field_validator

from pattern_stack.atoms.fields.types import (
    ConflictResolution,
    FieldType,
    FixedFieldSync,
    SourceType,
    SyncDirection,
)

# Reserved field names that conflict with system/Python
RESERVED_FIELD_NAMES: set[str] = {
    # System fields (BasePattern)
    "id",
    "created_at",
    "updated_at",
    "deleted_at",
    "reference_number",
    # Mixin fields
    "org_fields",
    "user_fields",
    "external_fields",
    # SQLAlchemy internals
    "metadata",
    "registry",
    "query",
    # Python keywords (from keyword module)
    *keyword.kwlist,
}


class SemanticImportance(str, Enum):
    """Semantic importance levels matching Field() ui_importance.

    These values align with Field() definition in atoms/patterns/fields.py:
    - primary: Most important, always show
    - secondary: Supporting information
    - tertiary: Optional/metadata field (default)

    For backward compatibility, also accepts severity-based values:
    - critical, high -> equivalent to primary
    - medium -> equivalent to secondary
    - low, minimal -> equivalent to tertiary
    """

    PRIMARY = "primary"
    SECONDARY = "secondary"
    TERTIARY = "tertiary"
    # Backward compatibility with severity values
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    MINIMAL = "minimal"


class UIMetadataSchema(BaseModel):
    """Validated schema for ui_metadata field in FieldDefinition API.

    Attributes match Field() ui_* parameters (without ui_ prefix):
    - label: Display label (ui_label)
    - type: Semantic UI type (ui_type)
    - importance: Business importance (ui_importance)
    - group: Field grouping (ui_group)
    - sortable: Whether sortable (ui_sortable)
    - filterable: Whether filterable (ui_filterable)
    - format: Format hints dict (ui_format)
    - visible: Whether visible (ui_visible)
    - help: Help text (ui_help)
    - placeholder: Placeholder text (ui_placeholder)

    Example:
        >>> metadata = UIMetadataSchema(
        ...     label="Sales Region",
        ...     importance="primary",
        ...     group="custom",
        ...     help="Select the region for this account"
        ... )
    """

    label: str | None = Field(default=None, description="Display label for the field")
    type: str | None = Field(
        default=None, description="Semantic UI type (text, select, etc.)"
    )
    importance: SemanticImportance | None = Field(
        default=None, description="Business importance: primary, secondary, tertiary"
    )
    group: str | None = Field(default=None, description="Logical grouping for forms")
    sortable: bool | None = Field(
        default=None, description="Whether field can be sorted"
    )
    filterable: bool | None = Field(
        default=None, description="Whether field can be filtered"
    )
    format: dict[str, Any] | None = Field(
        default=None, description="Format hints (e.g., {currency: 'USD', decimals: 2})"
    )
    visible: bool | None = Field(default=None, description="Whether visible by default")
    help: str | None = Field(default=None, description="Help text for forms/tooltips")
    placeholder: str | None = Field(
        default=None, description="Placeholder text for inputs"
    )

    model_config = ConfigDict(extra="forbid")  # Reject unknown keys


class FieldDefinitionCreate(BaseModel):
    """Schema for creating a field definition.

    Validates field name format and prevents reserved field names.

    Example:
        >>> data = FieldDefinitionCreate(
        ...     source_type=SourceType.ORG,
        ...     source_id=uuid.uuid4(),
        ...     entity_type="account",
        ...     field_name="region",
        ...     field_type=FieldType.SELECT,
        ...     choices=["West", "East", "Central"],
        ... )
    """

    source_type: SourceType = Field(
        ..., description="Source type: org, user, or external"
    )
    source_id: UUID = Field(..., description="ID of owning org, user, or integration")
    entity_type: str = Field(
        ..., max_length=50, description="Target entity type (e.g., 'account')"
    )
    field_name: str = Field(
        ...,
        max_length=100,
        pattern=r"^[a-z][a-z0-9_]*$",
        description="Field name (snake_case)",
    )
    field_type: FieldType = Field(..., description="Data type for validation")

    # UI Metadata - validated schema matching Field() ui_* attributes
    ui_metadata: UIMetadataSchema | None = Field(
        default=None,
        description="UI hints: label, importance, group, help, etc.",
    )

    # Validation
    required: bool = Field(default=False, description="Whether field is required")
    choices: list[str] | None = Field(
        default=None, description="Valid choices for SELECT/MULTISELECT"
    )
    validation_rules: dict[str, Any] | None = Field(
        default=None, description="Additional validation: {min, max, pattern}"
    )
    default_value: Any | None = Field(
        default=None, description="Default value for new records"
    )

    # Display
    display_order: int = Field(default=0, description="Sort order within source")
    visibility: str = Field(
        default="public",
        description="Who can see values: public, owner_only, admin_only",
    )

    # External integration fields (for source_type=external only)
    external_field_id: str | None = Field(
        default=None, description="External system's field identifier"
    )
    integration_type: str | None = Field(
        default=None, description="Integration type (e.g., 'salesforce')"
    )
    sync_direction: SyncDirection | None = Field(
        default=None, description="Sync direction for external fields"
    )

    @field_validator("field_name")
    @classmethod
    def validate_field_name(cls, v: str) -> str:
        """Ensure field name is not a reserved name."""
        if v.lower() in RESERVED_FIELD_NAMES:
            msg = f"'{v}' is a reserved field name"
            raise ValueError(msg)
        return v


class FieldDefinitionUpdate(BaseModel):
    """Schema for updating a field definition.

    All fields are optional - only provided fields are updated.
    Field name and type cannot be changed after creation.

    Example:
        >>> update = FieldDefinitionUpdate(
        ...     ui_metadata=UIMetadataSchema(label="Sales Region"),
        ...     choices=["West", "East", "Central", "International"],
        ... )
    """

    ui_metadata: UIMetadataSchema | None = None
    required: bool | None = None
    choices: list[str] | None = None
    validation_rules: dict[str, Any] | None = None
    default_value: Any | None = None
    display_order: int | None = None
    visibility: str | None = None
    is_active: bool | None = None


class FieldDefinitionResponse(BaseModel):
    """Schema for field definition API response.

    Includes all field definition attributes for display.

    Example:
        >>> response = FieldDefinitionResponse.model_validate(field_def)
        >>> print(response.field_name)  # "region"
    """

    id: UUID
    reference_number: str | None = None

    source_type: str
    source_id: UUID
    entity_type: str
    field_name: str
    field_type: str

    ui_metadata: dict[str, Any]
    required: bool
    choices: list[str] | None
    validation_rules: dict[str, Any] | None
    default_value: Any | None
    display_order: int
    visibility: str
    is_active: bool

    # External fields
    external_field_id: str | None
    integration_type: str | None
    sync_direction: str | None

    model_config = {"from_attributes": True}


class FieldValueUpdate(BaseModel):
    """Schema for updating custom field values on an entity.

    Used when setting custom field values via API. External fields
    are updated via sync, not direct API calls.

    Example:
        >>> update = FieldValueUpdate(
        ...     org_fields={"region": "West", "segment": "Enterprise"},
        ...     user_fields={"my_notes": "Call back Tuesday"},
        ... )
    """

    org_fields: dict[str, Any] | None = Field(
        default=None, description="Organization-defined field values to update"
    )
    user_fields: dict[str, Any] | None = Field(
        default=None, description="User's personal field values to update"
    )
    # Note: external_fields are updated via sync, not direct API


class ExtendedColumnMetadataResponse(BaseModel):
    """Extended metadata response including custom fields.

    Extends ColumnMetadataResponse to group fields by source, enabling
    UIs to render system fields separately from custom fields.

    Example:
        >>> response = ExtendedColumnMetadataResponse(
        ...     columns=[...],  # All fields flat
        ...     entity="account",
        ...     view="list",
        ...     by_source={
        ...         "system": [...],
        ...         "org": [...],
        ...         "user": [...],
        ...         "external": {"salesforce": [...], "hubspot": [...]},
        ...     },
        ... )
    """

    columns: list[dict[str, Any]] = Field(
        ..., description="All fields as flat list with source annotation"
    )
    entity: str = Field(..., description="Entity type (e.g., 'account')")
    view: str = Field(..., description="View context (e.g., 'list', 'detail')")
    version: str = Field(default="1.0", description="Metadata schema version")

    # Grouped by source for UI rendering
    by_source: dict[str, Any] = Field(
        default_factory=dict,
        description="Fields grouped by source: system, org, user, external:{type}",
    )


class ExternalFieldMappingCreate(BaseModel):
    """Schema for creating an external field mapping.

    Maps external system fields to local schema, including optional
    mapping to fixed model fields.

    Example:
        >>> mapping = ExternalFieldMappingCreate(
        ...     integration_id=salesforce_id,
        ...     integration_type="salesforce",
        ...     entity_type="account",
        ...     external_field="Name",
        ...     also_maps_to_fixed="name",
        ...     fixed_field_sync=FixedFieldSync.ON_CREATE,
        ... )
    """

    integration_id: UUID = Field(..., description="ID of the integration configuration")
    integration_type: str = Field(
        ..., max_length=50, description="Integration type (e.g., 'salesforce')"
    )
    entity_type: str = Field(..., max_length=50, description="Target entity type")
    external_field: str = Field(
        ..., max_length=255, description="Field name in external system"
    )

    also_maps_to_fixed: str | None = Field(
        default=None,
        max_length=100,
        description="Optional: also update this fixed model field",
    )
    fixed_field_sync: FixedFieldSync = Field(
        default=FixedFieldSync.ON_CREATE, description="When to sync to fixed field"
    )
    conflict_resolution: ConflictResolution = Field(
        default=ConflictResolution.EXTERNAL_WINS,
        description="How to resolve value conflicts",
    )
    transform_config: dict[str, Any] | None = Field(
        default=None,
        description="Value transformation rules (see TransformConfig type)",
    )


class ExternalFieldMappingResponse(BaseModel):
    """Schema for external field mapping API response."""

    id: UUID
    reference_number: str | None = None

    integration_id: UUID
    integration_type: str
    entity_type: str
    external_field: str

    also_maps_to_fixed: str | None
    fixed_field_sync: str
    conflict_resolution: str
    transform_config: dict[str, Any] | None
    is_active: bool

    model_config = {"from_attributes": True}
