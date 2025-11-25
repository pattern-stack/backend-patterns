"""Mixins for extensible fields support.

This module provides mixins that add custom field storage to Pattern Stack models,
enabling runtime schema extension with organization, user, and external fields.

Mixins:
    - ExtensibleFieldsMixin: Adds JSONB columns for custom field storage
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import text

from pattern_stack.atoms.patterns.fields import Field


class ExtensibleFieldsMixin:
    """Mixin that adds custom field columns to any Pattern Stack model.

    Adds three JSONB columns for storing custom field values from different sources:
    - org_fields: Organization-defined custom field values
    - user_fields: User's personal custom field values
    - external_fields: External integration fields: {integration_type: {field: value}}

    **Database Compatibility Note:**
    This mixin uses PostgreSQL JSONB columns with PostgreSQL-specific server defaults.
    The `server_default=text("'{}'::jsonb")` syntax is PostgreSQL-specific.
    For other databases, you may need to:
    - Remove or modify the server_default values
    - Use database-specific JSON column types
    - Handle defaults at the application level

    The mixin provides helper methods for getting/setting field values and
    retrieving all custom fields grouped by source.

    Usage:
        Apply this mixin to any Pattern Stack model that needs custom fields:

        >>> from pattern_stack.atoms.patterns.base import BasePattern
        >>> from pattern_stack.atoms.fields.mixins import ExtensibleFieldsMixin
        >>>
        >>> class Account(BasePattern, ExtensibleFieldsMixin):
        ...     __tablename__ = "accounts"
        ...     name = Field(str, required=True)
        >>>
        >>> account = Account(
        ...     name="Acme Corp",
        ...     org_fields={"region": "West", "segment": "Enterprise"},
        ...     user_fields={"my_notes": "Call back Tuesday"},
        ...     external_fields={"salesforce": {"SF_Score__c": 85}}
        ... )

    Field Storage Structure:
        - org_fields: Simple dict of {field_name: value}
        - user_fields: Simple dict of {field_name: value}
        - external_fields: Nested dict of {integration_type: {field_name: value}}

    Helper Methods:
        - get_field_value(field_name, source): Retrieve a custom field value
        - set_field_value(field_name, value, source): Set a custom field value
        - get_all_custom_fields(): Get all custom fields grouped by source

    Example:
        >>> account.set_field_value("region", "East", source="org")
        >>> account.get_field_value("region", source="org")
        'East'
        >>> account.set_field_value("Score__c", 90, source="external:salesforce")
        >>> account.get_all_custom_fields()
        {
            'org': {'region': 'East'},
            'user': {},
            'external': {'salesforce': {'Score__c': 90}}
        }
    """

    # Type annotations for runtime field values (set by SQLAlchemy at runtime)
    org_fields: dict[str, Any]
    user_fields: dict[str, Any]
    external_fields: dict[
        str, dict[str, Any]
    ]  # See IntegrationFields type for common keys

    # Field definitions (transformed to SQLAlchemy columns at class creation)
    org_fields = Field(  # type: ignore[assignment]
        dict,
        default=dict,
        required=True,
        server_default=text("'{}'::jsonb"),
        description="Organization-defined custom field values",
    )

    user_fields = Field(  # type: ignore[assignment]
        dict,
        default=dict,
        required=True,
        server_default=text("'{}'::jsonb"),
        description="User's personal custom field values",
    )

    external_fields = Field(  # type: ignore[assignment]
        dict,
        default=dict,
        required=True,
        server_default=text("'{}'::jsonb"),
        description="External integration fields: {integration_type: {field: value}}",
    )

    def get_field_value(self, field_name: str, source: str = "org") -> Any | None:
        """Get a custom field value by name and source.

        Args:
            field_name: Name of the custom field
            source: Source type - 'org', 'user', or 'external:{integration_type}'
                   For external fields, use format 'external:salesforce', etc.

        Returns:
            Field value if found, None otherwise

        Example:
            >>> account.get_field_value("region", source="org")
            'West'
            >>> account.get_field_value("Score__c", source="external:salesforce")
            85
            >>> account.get_field_value("missing", source="org")
            None
        """
        if source == "org":
            return self.org_fields.get(field_name)
        if source == "user":
            return self.user_fields.get(field_name)
        if source.startswith("external:"):
            # Extract integration type from source (e.g., "external:salesforce" -> "salesforce")
            integration_type = source.split(":", 1)[1]
            external_data = self.external_fields.get(integration_type, {})
            return external_data.get(field_name)
        return None

    def set_field_value(self, field_name: str, value: Any, source: str = "org") -> None:
        """Set a custom field value.

        Args:
            field_name: Name of the custom field
            value: Value to set
            source: Source type - 'org', 'user', or 'external:{integration_type}'

        Example:
            >>> account.set_field_value("region", "East", source="org")
            >>> account.set_field_value("my_notes", "Follow up Friday", source="user")
            >>> account.set_field_value("Score__c", 90, source="external:salesforce")
        """
        if source == "org":
            self.org_fields[field_name] = value
        elif source == "user":
            self.user_fields[field_name] = value
        elif source.startswith("external:"):
            integration_type = source.split(":", 1)[1]
            if integration_type not in self.external_fields:
                self.external_fields[integration_type] = {}
            self.external_fields[integration_type][field_name] = value

    def get_all_custom_fields(self) -> dict[str, dict[str, Any]]:
        """Get all custom field values grouped by source.

        Returns:
            Dictionary with structure:
            {
                'org': {field_name: value, ...},
                'user': {field_name: value, ...},
                'external': {
                    integration_type: {field_name: value, ...},
                    ...
                }
            }

        Example:
            >>> account.get_all_custom_fields()
            {
                'org': {'region': 'West', 'segment': 'Enterprise'},
                'user': {'my_notes': 'Call back Tuesday'},
                'external': {
                    'salesforce': {'SF_Score__c': 85, 'SF_Priority__c': 'High'}
                }
            }
        """
        return {
            "org": self.org_fields or {},
            "user": self.user_fields or {},
            "external": self.external_fields or {},
        }
