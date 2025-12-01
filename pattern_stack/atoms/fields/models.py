"""Database models for extensible fields system.

This module defines the SQLAlchemy models for runtime field definitions
and external field mappings that enable dynamic schema extension.

Models:
    - FieldDefinition: Runtime field definitions that extend model schemas
    - ExternalFieldMapping: Maps external system fields to local schema
"""

from __future__ import annotations

from typing import Any, cast
from uuid import UUID

from sqlalchemy import Index

from pattern_stack.atoms.fields.types import (
    ConflictResolution,
    FieldType,
    FixedFieldSync,
    SourceType,
    SyncDirection,
)
from pattern_stack.atoms.metadata.schemas import UIImportance, UIType
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.fields import Field


class FieldDefinition(BasePattern):
    """Runtime field definition with UI metadata.

    Stores custom field definitions that extend entity schemas dynamically.
    Fields can be defined at different scopes (org, user, external) and
    include validation rules and UI rendering metadata.

    Attributes:
        source_type: Source of the field definition (org, user, external)
        source_id: ID of the owning org, user, or integration
        entity_type: Target entity type (e.g., 'account', 'contact')
        field_name: Name of the custom field (snake_case)
        field_type: Data type for validation (FieldType enum)
        ui_metadata: UI rendering hints (label, importance, format, etc.)
        required: Whether the field is required
        choices: Valid choices for SELECT/MULTISELECT fields
        validation_rules: Additional validation rules (min, max, pattern)
        default_value: Default value for new records
        display_order: Sort order within source
        is_active: Whether the field is currently active
        visibility: Who can see values (public, owner_only, admin_only)
        external_field_id: External system's field identifier
        integration_type: Integration type (e.g., 'salesforce', 'hubspot')
        sync_direction: Sync direction for external fields

    Example:
        >>> field_def = FieldDefinition(
        ...     source_type=SourceType.ORG,
        ...     source_id=org_id,
        ...     entity_type="account",
        ...     field_name="region",
        ...     field_type=FieldType.SELECT,
        ...     choices=["West", "East", "Central"],
        ...     ui_metadata={"label": "Sales Region", "importance": "high"}
        ... )
    """

    __tablename__ = "field_definitions"

    class Pattern:
        """Pattern configuration for FieldDefinition."""

        entity = "field_definition"
        reference_prefix = "FLD"
        track_changes = True

    # Scope fields
    source_type = Field(
        str,
        required=True,
        max_length=20,
        choices=[st.value for st in SourceType],
        index=True,
        description="Source type: org, user, external, or system",
    )
    source_id = Field(
        UUID,
        required=True,
        index=True,
        description="ID of owning org, user, or integration",
    )
    entity_type = Field(
        str,
        required=True,
        max_length=50,
        index=True,
        description="Target entity type (e.g., 'account')",
    )

    # Field identity
    field_name = Field(
        str,
        required=True,
        max_length=100,
        description="Field name in snake_case",
    )
    field_type = Field(
        str,
        required=True,
        max_length=20,
        choices=[ft.value for ft in FieldType],
        description="Data type for validation",
    )

    # UI Metadata (JSONB)
    ui_metadata = Field(
        dict,
        default=dict,
        description="UI rendering hints (label, importance, format, etc.)",
    )

    # Validation
    required = Field(
        bool,
        default=False,
        description="Whether the field is required",
    )
    choices = Field(
        list,
        nullable=True,
        description="Valid choices for SELECT/MULTISELECT fields",
    )
    validation_rules = Field(
        dict,
        nullable=True,
        description="Additional validation rules (min, max, pattern)",
    )
    default_value = Field(
        dict,
        nullable=True,
        description="Default value for new records (stored as JSON)",
    )

    # Display
    display_order = Field(
        int,
        default=0,
        description="Sort order within source",
    )
    is_active = Field(
        bool,
        default=True,
        index=True,
        description="Whether the field is currently active",
    )
    visibility = Field(
        str,
        default="public",
        max_length=20,
        choices=["public", "owner_only", "admin_only"],
        description="Who can see values",
    )

    # External integration (for source_type=external)
    external_field_id = Field(
        str,
        nullable=True,
        max_length=255,
        description="External system's field identifier",
    )
    integration_type = Field(
        str,
        nullable=True,
        max_length=50,
        description="Integration type (e.g., 'salesforce', 'hubspot')",
    )
    sync_direction = Field(
        str,
        nullable=True,
        max_length=20,
        choices=[sd.value for sd in SyncDirection],
        description="Sync direction for external fields",
    )

    __table_args__ = (
        Index(
            "ix_field_definitions_unique_scope",
            "source_type",
            "source_id",
            "entity_type",
            "field_name",
            unique=True,
        ),
    )

    def validate_definition(self) -> None:
        """Validate field definition constraints.

        Raises:
            ValueError: If validation fails

        Validates:
            - SELECT/MULTISELECT fields must have choices
            - External fields must have integration_type and external_field_id
        """
        # Validate SELECT/MULTISELECT have choices
        if self.field_type in (FieldType.SELECT, FieldType.MULTISELECT) and (
            not self.choices or len(self.choices) == 0
        ):
            msg = f"Field type {self.field_type} requires choices to be defined"
            raise ValueError(msg)

        # Validate external fields have required integration metadata
        if self.source_type == SourceType.EXTERNAL:
            if not self.integration_type:
                msg = "External fields must have integration_type defined"
                raise ValueError(msg)
            if not self.external_field_id:
                msg = "External fields must have external_field_id defined"
                raise ValueError(msg)

    def to_column_metadata(self) -> dict[str, Any]:
        """Convert to ColumnMetadata-compatible dict for introspect_model() integration.

        This method produces output compatible with atoms/metadata/schemas.py
        ColumnMetadata schema, enabling runtime field definitions to be merged
        with system fields for dynamic UI generation.

        Returns:
            Dictionary with ColumnMetadata-compatible structure

        Example:
            >>> field_def = FieldDefinition(field_name="region", field_type=FieldType.SELECT, ...)
            >>> metadata = field_def.to_column_metadata()
            >>> print(metadata["field"])  # "region"
            >>> print(metadata["type"])   # UIType.BADGE (SELECT maps to BADGE)
        """
        # Map FieldType to UIType (using canonical UIType values)
        type_mapping = {
            FieldType.TEXT: UIType.TEXT,
            FieldType.TEXTAREA: UIType.TEXT,  # TEXTAREA → TEXT
            FieldType.NUMBER: UIType.NUMBER,
            FieldType.BOOLEAN: UIType.BOOLEAN,
            FieldType.DATE: UIType.DATE,
            FieldType.DATETIME: UIType.DATETIME,
            FieldType.EMAIL: UIType.EMAIL,
            FieldType.URL: UIType.URL,
            FieldType.PHONE: UIType.PHONE,
            FieldType.CURRENCY: UIType.MONEY,  # CURRENCY → MONEY
            FieldType.PERCENTAGE: UIType.PERCENT,  # PERCENTAGE → PERCENT
            FieldType.SELECT: UIType.BADGE,  # SELECT → BADGE
            FieldType.MULTISELECT: UIType.BADGE,  # MULTISELECT → BADGE
            FieldType.REFERENCE: UIType.ENTITY,  # REFERENCE → ENTITY
        }

        # Extract UI metadata with defaults
        ui_meta: dict[str, Any] = cast("dict[str, Any]", self.ui_metadata or {})
        label: str = cast("str", ui_meta.get("label", self.field_name))

        # Map importance from string to UIImportance enum
        # Supports both semantic values (primary/secondary/tertiary from Field())
        # and severity values (critical/high/medium/low/minimal) for backward compat
        importance_str: str = cast("str", ui_meta.get("importance", "tertiary"))
        importance_mapping = {
            # Semantic values (Field() style) -> Severity (UIImportance style)
            "primary": UIImportance.HIGH,
            "secondary": UIImportance.MEDIUM,
            "tertiary": UIImportance.LOW,
            # Severity values for backward compatibility
            "critical": UIImportance.CRITICAL,
            "high": UIImportance.HIGH,
            "medium": UIImportance.MEDIUM,
            "low": UIImportance.LOW,
            "minimal": UIImportance.MINIMAL,
        }
        importance = importance_mapping.get(importance_str, UIImportance.MEDIUM)

        # Build ColumnMetadata-compatible dict
        metadata: dict[str, Any] = {
            "field": self.field_name,
            "label": label,
            "type": type_mapping.get(FieldType(self.field_type), UIType.TEXT),
            "importance": importance,
            "required": self.required,
            "visible": self.is_active,
        }

        # Add optional fields if present
        group_val = ui_meta.get("group")
        if group_val:
            metadata["group"] = group_val

        sortable_val = ui_meta.get("sortable")
        if sortable_val is not None:
            metadata["sortable"] = sortable_val
        else:
            metadata["sortable"] = True  # Default

        filterable_val = ui_meta.get("filterable")
        if filterable_val is not None:
            metadata["filterable"] = filterable_val
        else:
            metadata["filterable"] = True  # Default

        format_val = ui_meta.get("format")
        if format_val:
            metadata["format"] = format_val

        # Map 'help' to 'description' for ColumnMetadata compatibility
        # UIMetadataSchema uses 'help' to match Field() ui_help attribute
        # Also accept 'description' for backward compatibility
        help_val = ui_meta.get("help") or ui_meta.get("description")
        if help_val or self.validation_rules:
            # Use ui_metadata help/description or generate from validation rules
            metadata["description"] = help_val

        placeholder_val = ui_meta.get("placeholder")
        if placeholder_val:
            metadata["placeholder"] = placeholder_val

        # Computed is always False for custom fields (they're user-editable)
        metadata["computed"] = False

        return metadata


class ExternalFieldMapping(BasePattern):
    """Maps external system fields to local schema.

    Defines how fields from external integrations (Salesforce, HubSpot, etc.)
    are mapped to the local schema, including optional mapping to fixed model
    fields with conflict resolution strategies.

    Attributes:
        integration_id: ID of the integration configuration
        integration_type: Integration type (e.g., 'salesforce', 'hubspot')
        entity_type: Target entity type
        external_field: Field name in external system
        also_maps_to_fixed: Optional fixed model field to also update
        fixed_field_sync: When to sync external values to fixed field
        conflict_resolution: How to resolve conflicts between local and external
        transform_config: Optional value transformation rules (TransformConfig type)
        is_active: Whether the mapping is currently active

    Example:
        >>> mapping = ExternalFieldMapping(
        ...     integration_id=salesforce_id,
        ...     integration_type="salesforce",
        ...     entity_type="account",
        ...     external_field="Name",
        ...     also_maps_to_fixed="name",
        ...     fixed_field_sync=FixedFieldSync.ON_CREATE,
        ...     conflict_resolution=ConflictResolution.EXTERNAL_WINS,
        ... )
    """

    __tablename__ = "external_field_mappings"

    class Pattern:
        """Pattern configuration for ExternalFieldMapping."""

        entity = "external_field_mapping"
        reference_prefix = "EFM"
        track_changes = True

    integration_id = Field(
        UUID,
        required=True,
        index=True,
        description="ID of the integration configuration",
    )
    integration_type = Field(
        str,
        required=True,
        max_length=50,
        description="Integration type (e.g., 'salesforce', 'hubspot')",
    )
    entity_type = Field(
        str,
        required=True,
        max_length=50,
        index=True,
        description="Target entity type",
    )
    external_field = Field(
        str,
        required=True,
        max_length=255,
        description="Field name in external system",
    )

    also_maps_to_fixed = Field(
        str,
        nullable=True,
        max_length=100,
        description="Optional fixed model field to also update",
    )
    fixed_field_sync = Field(
        str,
        default=FixedFieldSync.ON_CREATE,
        max_length=20,
        choices=[ffs.value for ffs in FixedFieldSync],
        description="When to sync external values to fixed field",
    )
    conflict_resolution = Field(
        str,
        default=ConflictResolution.EXTERNAL_WINS,
        max_length=20,
        choices=[cr.value for cr in ConflictResolution],
        description="How to resolve conflicts between local and external",
    )
    transform_config = Field(  # Type: TransformConfig | None (see types.py)
        dict,
        nullable=True,
        description="Optional value transformation rules (see TransformConfig type)",
    )
    is_active = Field(
        bool,
        default=True,
        index=True,
        description="Whether the mapping is currently active",
    )

    __table_args__ = (
        Index(
            "ix_external_field_mappings_unique_integration",
            "integration_id",
            "entity_type",
            "external_field",
            unique=True,
        ),
    )
