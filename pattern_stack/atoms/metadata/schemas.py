"""Metadata schemas for dynamic UI generation.

This module defines Pydantic schemas for column/field metadata that enable
frontends to dynamically render tables, forms, and detail views without
hardcoding field configurations.

Key Components:
- UIType: Semantic type vocabulary for field categorization
- UIImportance: Business priority levels for fields
- ColumnMetadata: Individual field metadata with UI hints
- ColumnMetadataResponse: API response wrapper for column metadata
- FieldGroupMetadata: Optional field grouping for forms

Example:
    ```python
    from pattern_stack.atoms.metadata import ColumnMetadata, UIType, UIImportance

    # Define field metadata
    email_metadata = ColumnMetadata(
        field="email",
        label="Email Address",
        type=UIType.EMAIL,
        importance=UIImportance.CRITICAL,
        sortable=True,
        filterable=True,
        required=True,
        description="User's primary email address",
        placeholder="you@example.com"
    )
    ```
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class UIType(str, Enum):
    """Display-focused UI types for field rendering.

    Canonical UIType vocabulary - 19 display-focused types that frontend
    consumes directly without translation.

    These types define HOW data should be displayed, not how it's stored
    or what input component to use.

    Attributes:
        TEXT: Plain text display
        PASSWORD: Masked text (●●●●●)
        NUMBER: Numeric display with formatting
        MONEY: Currency display (format: {currency, decimals})
        PERCENT: Percentage display (0.45 → "45%")
        DATE: Date only
        DATETIME: Date + time
        EMAIL: mailto: link
        URL: External link
        PHONE: tel: link
        BOOLEAN: Checkbox/Yes/No display
        BADGE: Colored chip (hash-based color)
        STATUS: Semantic chip (format: {statusColors})
        ENTITY: Icon + name, clickable to detail
        USER: Avatar + name
        JSON: Pretty-printed JSON
        IMAGE: Image thumbnail
        RATING: Star rating display
        COLOR: Color swatch
        FILE: File icon + name + size
    """

    # Text
    TEXT = "text"  # Plain text display
    PASSWORD = "password"  # Masked text (●●●●●)

    # Numbers
    NUMBER = "number"  # Numeric display with formatting
    MONEY = "money"  # Currency display (format: {currency, decimals})
    PERCENT = "percent"  # Percentage display (0.45 → "45%")

    # Dates
    DATE = "date"  # Date only
    DATETIME = "datetime"  # Date + time

    # Links (clickable)
    EMAIL = "email"  # mailto: link
    URL = "url"  # External link
    PHONE = "phone"  # tel: link

    # Boolean
    BOOLEAN = "boolean"  # Checkbox/Yes/No display

    # Visual chips/badges
    BADGE = "badge"  # Colored chip (hash-based color)
    STATUS = "status"  # Semantic chip (format: {statusColors})

    # References (entity links)
    ENTITY = "entity"  # Icon + name, clickable to detail
    USER = "user"  # Avatar + name

    # Special displays
    JSON = "json"  # Pretty-printed JSON
    IMAGE = "image"  # Image thumbnail
    RATING = "rating"  # Star rating display
    COLOR = "color"  # Color swatch
    FILE = "file"  # File icon + name + size


class UIImportance(str, Enum):
    """Business importance levels for field prioritization.

    Indicates the business priority of a field, used to determine:
    - Which fields to show in list views (critical/high)
    - Which fields to highlight in detail views
    - Required field indicators in forms
    - Field ordering in auto-generated UIs

    Attributes:
        CRITICAL: Must-have field, always visible (e.g., name, email, status)
        HIGH: Important field, visible in most contexts (e.g., created_at, value)
        MEDIUM: Supporting field, visible in detail views (e.g., description)
        LOW: Optional field, show on demand (e.g., tags, metadata)
        MINIMAL: Rarely needed, hide by default (e.g., internal IDs)
    """

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    MINIMAL = "minimal"


class EntityReference(BaseModel):
    """Resolution info for FK references.

    Used when type is ENTITY or USER to enable automatic foreign key
    resolution - displaying related entity names instead of raw UUIDs.

    Attributes:
        entity: Target entity name (plural form, e.g., "categories", "accounts")
        display_field: Field to display from resolved entity (e.g., "name", "title")
        endpoint: Optional custom endpoint. Defaults to /{entity}/{id}

    Example:
        ```python
        EntityReference(
            entity="categories",
            display_field="name"
        )
        ```
    """

    entity: str = Field(..., description="Target entity name (plural)")
    display_field: str = Field(
        default="name", description="Field to display from resolved entity"
    )
    endpoint: str | None = Field(
        None, description="Custom endpoint. Defaults to /{entity}/{id}"
    )


class ColumnMetadata(BaseModel):
    """Metadata for a single column/field.

    Describes all UI-relevant properties of a model field to enable
    dynamic rendering of tables, forms, and detail views.

    Attributes:
        field: Model field name (e.g., "email", "created_at")
        label: Human-readable field label for UI display
        type: Semantic UI type for rendering
        importance: Business priority level
        group: Optional logical grouping (e.g., "Contact Info", "Timestamps")
        sortable: Whether field can be sorted in list views
        filterable: Whether field can be filtered in list views
        format: Optional format hints (e.g., {"currency": "USD", "decimals": 2})
        description: Help text shown in forms/tooltips
        placeholder: Placeholder text for form inputs
        visible: Whether field is visible by default
        required: Whether field is required (validation hint for forms)
        computed: Whether field is computed/derived (read-only hint)
        source: Field source - "system" (model introspection), "org" (organization
            custom fields), "user" (user custom fields), or "external:{type}"
            (integration fields like "external:salesforce")

    Example:
        ```python
        ColumnMetadata(
            field="deal_value",
            label="Deal Value",
            type=UIType.MONEY,
            importance=UIImportance.HIGH,
            group="Financial",
            sortable=True,
            filterable=True,
            format={"currency": "USD", "decimals": 2},
            description="Total value of the deal in USD",
            required=True,
            computed=False,
            source="system"  # or "org", "user", "external:salesforce"
        )
        ```
    """

    field: str = Field(..., description="Model field name")
    label: str = Field(..., description="Human-readable label for UI display")
    type: UIType = Field(..., description="Semantic UI type for rendering")
    importance: UIImportance = Field(..., description="Business priority level")
    group: str | None = Field(None, description="Logical grouping for forms")
    sortable: bool = Field(default=True, description="Whether field can be sorted")
    filterable: bool = Field(default=True, description="Whether field can be filtered")
    format: dict[str, Any] | None = Field(
        None, description="Optional format hints (e.g., currency, decimals)"
    )
    description: str | None = Field(None, description="Help text for forms/tooltips")
    placeholder: str | None = Field(None, description="Placeholder text for inputs")
    visible: bool = Field(default=True, description="Whether visible by default")
    required: bool = Field(default=False, description="Whether field is required")
    computed: bool = Field(
        default=False, description="Whether field is computed/derived (read-only)"
    )
    source: str = Field(
        default="system",
        description="Field source: 'system' (model), 'org', 'user', or 'external:{type}'",
    )
    options: list[str] | None = Field(
        None,
        description="Available choices for BADGE/STATUS types (from Field.choices or Enum)",
    )
    reference: EntityReference | None = Field(
        None,
        description="FK resolution info. Present when type is ENTITY or USER.",
    )


class ColumnMetadataResponse(BaseModel):
    """API response containing column metadata for an entity.

    Returned by metadata endpoints (e.g., GET /accounts/columns) to provide
    frontend with field metadata for dynamic rendering.

    Attributes:
        columns: List of column metadata objects
        entity: Entity name (e.g., "account", "activity", "deal")
        view: View context (e.g., "list", "detail", "form")
        version: Metadata schema version (e.g., "1.0")

    Example:
        ```python
        ColumnMetadataResponse(
            columns=[
                ColumnMetadata(field="id", label="ID", type=UIType.TEXT, ...),
                ColumnMetadata(field="name", label="Name", type=UIType.TEXT, ...)
            ],
            entity="account",
            view="list",
            version="1.0"
        )
        ```
    """

    columns: list[ColumnMetadata] = Field(..., description="List of column metadata")
    entity: str = Field(..., description="Entity name (e.g., 'account', 'activity')")
    view: str = Field(..., description="View context (e.g., 'list', 'detail', 'form')")
    version: str = Field(default="1.0", description="Metadata schema version")


class FieldGroupMetadata(BaseModel):
    """Metadata for field grouping in forms.

    Optional enhancement for organizing related fields into collapsible
    sections in form views.

    Attributes:
        name: Group identifier (e.g., "contact_info", "timestamps")
        label: Human-readable group label
        description: Optional description of the group's purpose
        order: Display order (lower = earlier)
        collapsible: Whether group can be collapsed
        collapsed_default: Whether group is collapsed by default

    Example:
        ```python
        FieldGroupMetadata(
            name="contact_info",
            label="Contact Information",
            description="Primary contact details",
            order=1,
            collapsible=True,
            collapsed_default=False
        )
        ```
    """

    name: str = Field(..., description="Group identifier")
    label: str = Field(..., description="Human-readable group label")
    description: str | None = Field(None, description="Group description")
    order: int = Field(default=0, description="Display order (lower = earlier)")
    collapsible: bool = Field(default=True, description="Whether group can collapse")
    collapsed_default: bool = Field(
        default=False, description="Whether collapsed by default"
    )
