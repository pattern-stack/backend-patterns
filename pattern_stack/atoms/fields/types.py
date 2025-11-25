"""Field type definitions for extensible fields system.

This module defines the core enumerations used throughout the extensible fields
system for type categorization, source tracking, and sync configuration.

Key Enums:
    - FieldType: Supported data types for custom fields (validation/storage)
    - SourceType: Source types for field definitions (org, user, external)
    - SyncDirection: Sync direction for external field mappings
    - ConflictResolution: How to resolve conflicts between local and external values
    - FixedFieldSync: When to sync external values to fixed model fields

Key TypedDicts:
    - TransformConfig: Type-safe structure for value transformations
    - IntegrationFields: Type-safe structure for external integration field values
"""

from __future__ import annotations

from enum import Enum
from typing import Any, TypedDict


class FieldType(str, Enum):
    """Supported field types for custom fields.

    These types define how field values are validated and stored.
    Maps to UIType in atoms/metadata/schemas.py for frontend rendering.

    Attributes:
        TEXT: Short text input (max ~255 chars)
        TEXTAREA: Multi-line text (longer content)
        NUMBER: Numeric value (integer or float)
        BOOLEAN: True/false value
        DATE: Date without time (YYYY-MM-DD)
        DATETIME: Date with time (ISO 8601)
        EMAIL: Email address with validation
        URL: URL with validation
        PHONE: Phone number (basic validation)
        CURRENCY: Monetary value (2 decimal places)
        PERCENTAGE: Percentage value (0-100)
        SELECT: Single choice from predefined options
        MULTISELECT: Multiple choices from predefined options
        REFERENCE: Foreign key reference to another entity (UUID)
    """

    TEXT = "text"
    TEXTAREA = "textarea"
    NUMBER = "number"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    EMAIL = "email"
    URL = "url"
    PHONE = "phone"
    CURRENCY = "currency"
    PERCENTAGE = "percentage"
    SELECT = "select"
    MULTISELECT = "multiselect"
    REFERENCE = "reference"


class SourceType(str, Enum):
    """Source types for custom field definitions.

    Indicates who owns/defined the field:
    - SYSTEM: Built-in fields from the model (introspected, not stored)
    - ORG: Organization-defined fields for all users in the org
    - USER: User's personal custom fields
    - EXTERNAL: Fields synced from external integrations

    Attributes:
        SYSTEM: Built-in fields from model definition (not persisted)
        ORG: Organization-defined custom fields
        USER: User-defined personal fields
        EXTERNAL: Fields from external integrations (Salesforce, HubSpot, etc.)
    """

    SYSTEM = "system"
    ORG = "org"
    USER = "user"
    EXTERNAL = "external"


class SyncDirection(str, Enum):
    """Sync direction for external field mappings.

    Controls data flow between local and external systems.

    Attributes:
        INBOUND: External -> Local only (read from external)
        OUTBOUND: Local -> External only (write to external)
        BIDIRECTIONAL: Both directions (full sync)
    """

    INBOUND = "inbound"
    OUTBOUND = "outbound"
    BIDIRECTIONAL = "bidirectional"


class ConflictResolution(str, Enum):
    """How to resolve conflicts between local and external values.

    When both local and external systems have different values for the same
    field, this determines which value wins.

    Attributes:
        EXTERNAL_WINS: Always use external value
        LOCAL_WINS: Always use local value
        NEWEST_WINS: Use the most recently updated value
        MANUAL: Require manual resolution (flag for user review)
    """

    EXTERNAL_WINS = "external_wins"
    LOCAL_WINS = "local_wins"
    NEWEST_WINS = "newest_wins"
    MANUAL = "manual"


class FixedFieldSync(str, Enum):
    """When to sync external values to fixed model fields.

    Controls when external data should update fixed (schema-defined) fields
    on the model, as opposed to just storing in external_fields JSONB.

    Attributes:
        ALWAYS: Every sync overwrites the fixed field
        ON_CREATE: Only when creating new records
        MANUAL: User must explicitly approve the sync
        NEVER: Never map to fixed fields (external_fields only)
    """

    ALWAYS = "always"
    ON_CREATE = "on_create"
    MANUAL = "manual"
    NEVER = "never"


class TransformConfig(TypedDict, total=False):
    """Configuration for value transformations during sync.

    Attributes:
        type: Transform type identifier ("mapping", "format", etc.)
        map: For type="mapping", a dict of value -> transformed_value
        format: For type="format", a format string template

    Example:
        >>> config: TransformConfig = {
        ...     "type": "mapping",
        ...     "map": {"active": "Active", "inactive": "Inactive"}
        ... }
    """

    type: str
    map: dict[str, str]
    format: str


class IntegrationFields(TypedDict, total=False):
    """Type-safe structure for external integration field values.

    Each key is an integration type, mapping to field name -> value.

    Attributes:
        salesforce: Field values from Salesforce integration
        hubspot: Field values from HubSpot integration
        zapier: Field values from Zapier integration
        custom: Field values from custom integrations

    Example:
        >>> fields: IntegrationFields = {
        ...     "salesforce": {"Score__c": 85, "Industry": "Technology"},
        ...     "hubspot": {"lifecycle_stage": "customer"}
        ... }
    """

    salesforce: dict[str, Any]
    hubspot: dict[str, Any]
    zapier: dict[str, Any]
    custom: dict[str, Any]
