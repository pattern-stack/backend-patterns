"""Field registry service for aggregating system and custom fields.

This module provides the FieldRegistry service which combines system fields
(from model introspection) with custom field definitions (from database) to
provide a unified view of all fields available on an entity.

Example:
    >>> from pattern_stack.atoms.fields.registry import FieldRegistry
    >>> from myapp.models import Account
    >>>
    >>> registry = FieldRegistry(db_session)
    >>> metadata = await registry.get_effective_fields(
    ...     model_class=Account,
    ...     source_id=org_id,
    ...     user_id=current_user_id,
    ...     integration_types=["salesforce"],
    ...     view="list"
    ... )
    >>> # metadata contains system fields + org fields + user fields + external fields
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import select

from pattern_stack.atoms.fields.models import FieldDefinition
from pattern_stack.atoms.fields.types import FieldType, SourceType
from pattern_stack.atoms.fields.validators import validate_field_value
from pattern_stack.atoms.metadata.introspection import introspect_model

if TYPE_CHECKING:
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession


class FieldRegistry:
    """Registry for aggregating system and custom field metadata.

    Combines:
    - System fields: Introspected from model using atoms/metadata/introspection.py
    - Custom fields: Loaded from FieldDefinition table (org, user, external)

    The registry provides a unified view of all fields with proper source attribution
    and supports validation of field values against their definitions.

    Attributes:
        session: Database session for loading custom field definitions

    Example:
        >>> registry = FieldRegistry(db_session)
        >>> metadata = await registry.get_effective_fields(
        ...     model_class=Account,
        ...     source_id=org_id,
        ...     user_id=current_user_id,
        ...     integration_types=["salesforce"],
        ...     view="list"
        ... )
    """

    def __init__(self, session: AsyncSession):
        """Initialize the field registry.

        Args:
            session: Database session for loading custom field definitions
        """
        self.session = session

    async def get_effective_fields(
        self,
        model_class: type,
        source_id: UUID,
        user_id: UUID | None = None,
        integration_types: list[str] | None = None,
        view: str = "list",
    ) -> dict[str, Any]:
        """Get all effective fields for an entity.

        Aggregates system fields (from model introspection) with custom field
        definitions from the database, providing a complete view of all fields
        available on the entity.

        Args:
            model_class: Model class to introspect for system fields
            source_id: Organization ID for loading org-level custom fields
            user_id: Optional user ID for loading user-specific custom fields
            integration_types: Optional list of integration types to include
                              (e.g., ["salesforce", "hubspot"])
            view: View context for field filtering (e.g., "list", "detail")

        Returns:
            Dictionary with structure:
            {
                "columns": [...],  # Flat list of all field metadata
                "entity": "...",   # Entity table name
                "view": "...",     # View context
                "version": "1.0",  # Metadata schema version
                "by_source": {
                    "system": [...],      # System fields from model
                    "org": [...],         # Organization custom fields
                    "user": [...],        # User custom fields
                    "external": {         # External integration fields
                        "salesforce": [...],
                        "hubspot": [...]
                    }
                }
            }

        Example:
            >>> metadata = await registry.get_effective_fields(
            ...     model_class=Account,
            ...     source_id=org_id,
            ...     user_id=user_id,
            ...     integration_types=["salesforce"],
            ...     view="list"
            ... )
        """
        result: dict[str, Any] = {
            "columns": [],
            "entity": getattr(model_class, "__tablename__", "unknown"),
            "view": view,
            "version": "1.0",
            "by_source": {
                "system": [],
                "org": [],
                "user": [],
                "external": {},
            },
        }

        # Get system fields via introspection
        system_fields = introspect_model(model_class, view=view)
        for field in system_fields:
            field["source"] = "system"
            result["columns"].append(field)
        result["by_source"]["system"] = system_fields

        # Get entity type for querying custom fields
        entity_type = result["entity"]

        # Get org field definitions from database
        org_fields = await self._load_custom_fields(
            entity_type=entity_type,
            source_type=SourceType.ORG,
            source_id=source_id,
        )
        result["by_source"]["org"] = org_fields
        result["columns"].extend(org_fields)

        # Get user field definitions (optional)
        if user_id is not None:
            user_fields = await self._load_custom_fields(
                entity_type=entity_type,
                source_type=SourceType.USER,
                source_id=user_id,
            )
            result["by_source"]["user"] = user_fields
            result["columns"].extend(user_fields)

        # Get external field definitions
        if integration_types:
            external_fields_dict: dict[str, list[dict[str, Any]]] = {}
            for integration_type in integration_types:
                fields = await self._load_external_fields(
                    entity_type=entity_type,
                    source_id=source_id,
                    integration_type=integration_type,
                )
                if fields:
                    external_fields_dict[integration_type] = fields
                    result["columns"].extend(fields)

            result["by_source"]["external"] = external_fields_dict

        return result

    async def _load_custom_fields(
        self,
        entity_type: str,
        source_type: SourceType,
        source_id: UUID,
    ) -> list[dict[str, Any]]:
        """Load custom field definitions from database.

        Args:
            entity_type: Entity type to load fields for
            source_type: Source type (ORG or USER)
            source_id: Source ID (org or user UUID)

        Returns:
            List of field metadata dictionaries, ordered by display_order
        """
        stmt = (
            select(FieldDefinition)
            .where(FieldDefinition.entity_type == entity_type)
            .where(FieldDefinition.source_type == source_type)
            .where(FieldDefinition.source_id == source_id)
            .where(FieldDefinition.is_active == True)  # noqa: E712
            .order_by(FieldDefinition.display_order)
        )

        result = await self.session.execute(stmt)
        field_defs = result.scalars().all()

        fields = []
        for field_def in field_defs:
            metadata = field_def.to_column_metadata()
            metadata["source"] = source_type.value
            fields.append(metadata)

        return fields

    async def _load_external_fields(
        self,
        entity_type: str,
        source_id: UUID,
        integration_type: str,
    ) -> list[dict[str, Any]]:
        """Load external integration field definitions from database.

        Args:
            entity_type: Entity type to load fields for
            source_id: Organization ID
            integration_type: Integration type (e.g., "salesforce", "hubspot")

        Returns:
            List of field metadata dictionaries, ordered by display_order
        """
        stmt = (
            select(FieldDefinition)
            .where(FieldDefinition.entity_type == entity_type)
            .where(FieldDefinition.source_type == SourceType.EXTERNAL)
            .where(FieldDefinition.source_id == source_id)
            .where(FieldDefinition.integration_type == integration_type)
            .where(FieldDefinition.is_active == True)  # noqa: E712
            .order_by(FieldDefinition.display_order)
        )

        result = await self.session.execute(stmt)
        field_defs = result.scalars().all()

        fields = []
        for field_def in field_defs:
            metadata = field_def.to_column_metadata()
            metadata["source"] = "external"
            fields.append(metadata)

        return fields

    async def get_field_definition(
        self,
        entity_type: str,
        field_name: str,
        source_type: str,
        source_id: UUID,
    ) -> FieldDefinition | None:
        """Get a specific field definition.

        Args:
            entity_type: Entity type (e.g., "accounts")
            field_name: Field name to look up
            source_type: Source type ("org", "user", "external")
            source_id: Source ID (org/user UUID)

        Returns:
            FieldDefinition if found, None otherwise

        Example:
            >>> field_def = await registry.get_field_definition(
            ...     entity_type="accounts",
            ...     field_name="region",
            ...     source_type="org",
            ...     source_id=org_id
            ... )
        """
        stmt = (
            select(FieldDefinition)
            .where(FieldDefinition.entity_type == entity_type)
            .where(FieldDefinition.field_name == field_name)
            .where(FieldDefinition.source_type == source_type)
            .where(FieldDefinition.source_id == source_id)
        )

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def validate_field_values(
        self,
        entity_type: str,
        source_id: UUID,
        values: dict[str, Any],
        source_type: str = "org",
    ) -> dict[str, Any]:
        """Validate field values against their definitions.

        Loads field definitions from the database and validates each value
        using the validators from atoms/fields/validators.py. Unknown fields
        are silently ignored.

        Args:
            entity_type: Entity type (e.g., "accounts")
            source_id: Source ID (org/user UUID)
            values: Dictionary of field_name -> value to validate
            source_type: Source type ("org", "user", "external")

        Returns:
            Dictionary of validated (and possibly coerced) values for known fields

        Raises:
            FieldValidationError: If any field value fails validation

        Example:
            >>> validated = await registry.validate_field_values(
            ...     entity_type="accounts",
            ...     source_id=org_id,
            ...     values={"region": "West", "score": "85"},
            ...     source_type="org"
            ... )
            >>> # validated = {"region": "West", "score": 85}  # score coerced to int
        """
        # Load all field definitions for this entity and source
        stmt = (
            select(FieldDefinition)
            .where(FieldDefinition.entity_type == entity_type)
            .where(FieldDefinition.source_type == source_type)
            .where(FieldDefinition.source_id == source_id)
            .where(FieldDefinition.is_active == True)  # noqa: E712
        )

        result = await self.session.execute(stmt)
        field_defs = result.scalars().all()

        # Build lookup map of field_name -> definition
        field_def_map = {fd.field_name: fd for fd in field_defs}

        # Validate each value
        validated = {}
        for field_name, value in values.items():
            # Skip unknown fields
            if field_name not in field_def_map:
                continue

            field_def = field_def_map[field_name]

            # Validate using the field validator
            validated_value = validate_field_value(
                field_name=field_name,
                value=value,
                field_type=FieldType(field_def.field_type),
                required=field_def.required,
                choices=field_def.choices,
                validation_rules=field_def.validation_rules,
            )

            validated[field_name] = validated_value

        return validated
