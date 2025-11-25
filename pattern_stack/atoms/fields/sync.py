"""External field sync service with conflict resolution.

This module provides the ExternalSyncService which handles syncing data
between external integrations (Salesforce, HubSpot, etc.) and local entities,
with configurable conflict resolution and fixed field mapping.

Example:
    >>> from pattern_stack.atoms.fields.sync import ExternalSyncService
    >>>
    >>> sync_service = ExternalSyncService(db_session)
    >>> result = await sync_service.sync_inbound(
    ...     entity=account,
    ...     integration_type="salesforce",
    ...     external_data={"Name": "Acme Corp", "Industry": "Technology"}
    ... )
    >>> print(result.fields_updated)  # ["name", "industry"]
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from sqlalchemy import select

from pattern_stack.atoms.fields.models import ExternalFieldMapping, FieldDefinition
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

if TYPE_CHECKING:
    from datetime import datetime

    from sqlalchemy.ext.asyncio import AsyncSession

# Known integration types - extend as new integrations are added
KNOWN_INTEGRATIONS: set[str] = {"salesforce", "hubspot", "zapier", "custom"}


@dataclass
class SyncResult:
    """Result of a sync operation.

    Attributes:
        fields_updated: List of field names that were successfully updated
        fields_skipped: List of field names that were skipped (e.g., conflicts)
        errors: List of error dictionaries with field name and error message
        success: Overall success flag (True if no errors)

    Example:
        >>> result = SyncResult(
        ...     fields_updated=["name", "industry"],
        ...     fields_skipped=[],
        ...     errors=[],
        ...     success=True
        ... )
    """

    fields_updated: list[str]
    fields_skipped: list[str]
    errors: list[dict[str, Any]]
    success: bool


class ExternalSyncService:
    """Service for syncing external integration field values.

    Handles:
    - Inbound sync: External -> Local
    - Outbound sync: Local -> External
    - Conflict resolution per ConflictResolution enum
    - Fixed field mapping with configurable sync policies

    Attributes:
        session: Database session for loading mappings and field definitions

    Example:
        >>> sync_service = ExternalSyncService(db_session)
        >>> await sync_service.sync_inbound(
        ...     entity=account,
        ...     integration_type="salesforce",
        ...     external_data={"Name": "Acme Corp", "Industry": "Technology"}
        ... )
    """

    def __init__(self, session: AsyncSession):
        """Initialize the external sync service.

        Args:
            session: Database session for loading mappings and definitions
        """
        self.session = session

    async def sync_inbound(
        self,
        entity: Any,
        integration_type: str,
        external_data: dict[str, Any],
        force: bool = False,
    ) -> SyncResult:
        """Sync external data into local entity.

        For each field in external_data:
        1. Look up ExternalFieldMapping and FieldDefinition
        2. Apply any transform_config
        3. Validate the value
        4. Store in entity.external_fields[integration_type][field]
        5. If also_maps_to_fixed is set, optionally update fixed field
           based on fixed_field_sync policy

        Args:
            entity: Entity with ExtensibleFieldsMixin to sync data into
            integration_type: Integration type (e.g., "salesforce", "hubspot")
            external_data: Dictionary of external_field_name -> value
            force: If True, ignore conflict resolution and always update

        Returns:
            SyncResult with fields_updated, fields_skipped, errors, and success flag

        Example:
            >>> result = await sync_service.sync_inbound(
            ...     entity=account,
            ...     integration_type="salesforce",
            ...     external_data={"Score__c": 85, "Industry": "Technology"}
            ... )
        """
        # Validate integration type
        if integration_type not in KNOWN_INTEGRATIONS:
            msg = f"Unknown integration type: {integration_type}. Known types: {', '.join(sorted(KNOWN_INTEGRATIONS))}"
            raise ValueError(msg)

        fields_updated: list[str] = []
        fields_skipped: list[str] = []
        errors: list[dict[str, Any]] = []

        # Get entity type from entity
        entity_type = getattr(entity, "__tablename__", "unknown")

        # Ensure external_fields dict exists and has integration type
        if not hasattr(entity, "external_fields"):
            entity.external_fields = {}
        if integration_type not in entity.external_fields:
            entity.external_fields[integration_type] = {}

        # Load field definitions and mappings for this integration
        field_defs_map = await self._load_field_definitions(
            entity_type=entity_type,
            integration_type=integration_type,
        )
        mappings_map = await self._load_field_mappings(
            entity_type=entity_type,
            integration_type=integration_type,
        )

        # Process each external field
        for external_field, external_value in external_data.items():
            try:
                # Find field definition by external_field_id
                field_def = None
                for fd in field_defs_map.values():
                    if fd.external_field_id == external_field:
                        field_def = fd
                        break

                if not field_def:
                    # No field definition for this external field, skip
                    continue

                local_field_name = field_def.field_name

                # Apply transform if configured
                mapping = mappings_map.get(external_field)
                if mapping and mapping.transform_config:
                    external_value = self._apply_transform(
                        external_value, mapping.transform_config
                    )

                # Validate the value
                validated_value = validate_field_value(
                    field_name=local_field_name,
                    value=external_value,
                    field_type=FieldType(field_def.field_type),
                    required=field_def.required,
                    choices=field_def.choices,
                    validation_rules=field_def.validation_rules,
                )

                # Store in external_fields
                entity.external_fields[integration_type][local_field_name] = (
                    validated_value
                )
                fields_updated.append(local_field_name)

                # Check if should also update fixed field
                if mapping and mapping.also_maps_to_fixed:
                    await self._maybe_update_fixed_field(
                        entity=entity,
                        fixed_field=mapping.also_maps_to_fixed,
                        value=validated_value,
                        sync_policy=FixedFieldSync(mapping.fixed_field_sync),
                    )

            except FieldValidationError as e:
                # Validation error - record and skip
                errors.append(
                    {
                        "field": external_field,
                        "error": str(e),
                        "value": external_value,
                    }
                )
                fields_skipped.append(
                    field_def.field_name if field_def else external_field
                )
            except Exception as e:
                # Unexpected error - record and skip
                errors.append(
                    {
                        "field": external_field,
                        "error": f"Unexpected error: {e!s}",
                        "value": external_value,
                    }
                )
                fields_skipped.append(
                    field_def.field_name if field_def else external_field
                )

        return SyncResult(
            fields_updated=fields_updated,
            fields_skipped=fields_skipped,
            errors=errors,
            success=len(errors) == 0,
        )

    def _apply_transform(self, value: Any, transform_config: dict[str, Any]) -> Any:
        """Apply transform configuration to a value.

        Supports:
        - mapping: Map values using a lookup dict
        - More transform types can be added as needed

        Args:
            value: Value to transform
            transform_config: Transform configuration dict (see TransformConfig type)

        Returns:
            Transformed value
        """
        transform_type = transform_config.get("type")

        if transform_type == "mapping":
            # Map values using lookup dict
            mapping = transform_config.get("map", {})
            str_value = str(value)
            return mapping.get(str_value, value)

        # Unknown transform type or no transform
        return value

    async def _maybe_update_fixed_field(
        self,
        entity: Any,
        fixed_field: str,
        value: Any,
        sync_policy: FixedFieldSync,
    ) -> None:
        """Maybe update a fixed model field based on sync policy.

        Args:
            entity: Entity to update
            fixed_field: Name of the fixed field to update
            value: Value to set
            sync_policy: FixedFieldSync policy (ALWAYS, ON_CREATE, MANUAL, NEVER)
        """
        if sync_policy == FixedFieldSync.NEVER:
            return

        if sync_policy == FixedFieldSync.ALWAYS:
            # Always update
            setattr(entity, fixed_field, value)
            return

        if sync_policy == FixedFieldSync.ON_CREATE:
            # Only update if current value is None
            current_value = getattr(entity, fixed_field, None)
            if current_value is None:
                setattr(entity, fixed_field, value)
            return

        if sync_policy == FixedFieldSync.MANUAL:
            # Don't auto-update, requires manual intervention
            # In the future, this could flag for review
            return

    async def _load_field_definitions(
        self,
        entity_type: str,
        integration_type: str,
    ) -> dict[str, FieldDefinition]:
        """Load field definitions for an integration.

        Args:
            entity_type: Entity type to load fields for
            integration_type: Integration type (e.g., "salesforce")

        Returns:
            Dictionary mapping field_name -> FieldDefinition
        """
        stmt = (
            select(FieldDefinition)
            .where(FieldDefinition.entity_type == entity_type)
            .where(FieldDefinition.source_type == SourceType.EXTERNAL)
            .where(FieldDefinition.integration_type == integration_type)
            .where(FieldDefinition.is_active == True)  # noqa: E712
        )

        result = await self.session.execute(stmt)
        field_defs = result.scalars().all()

        return {fd.field_name: fd for fd in field_defs}

    async def _load_field_mappings(
        self,
        entity_type: str,
        integration_type: str,
    ) -> dict[str, ExternalFieldMapping]:
        """Load field mappings for an integration.

        Args:
            entity_type: Entity type to load mappings for
            integration_type: Integration type (e.g., "salesforce")

        Returns:
            Dictionary mapping external_field -> ExternalFieldMapping
        """
        stmt = (
            select(ExternalFieldMapping)
            .where(ExternalFieldMapping.entity_type == entity_type)
            .where(ExternalFieldMapping.integration_type == integration_type)
            .where(ExternalFieldMapping.is_active == True)  # noqa: E712
        )

        result = await self.session.execute(stmt)
        mappings = result.scalars().all()

        return {m.external_field: m for m in mappings}

    async def sync_outbound(
        self,
        entity: Any,
        integration_type: str,
    ) -> dict[str, Any]:
        """Get data to sync from local entity to external system.

        Returns a dictionary of external_field -> value for all fields with
        sync_direction in (OUTBOUND, BIDIRECTIONAL).

        Args:
            entity: Entity with ExtensibleFieldsMixin to get data from
            integration_type: Integration type (e.g., "salesforce")

        Returns:
            Dictionary of external_field_name -> value to send to external system

        Example:
            >>> data = await sync_service.sync_outbound(
            ...     entity=account,
            ...     integration_type="salesforce"
            ... )
            >>> # data = {"Score__c": 85, "Industry": "Technology"}
        """
        entity_type = getattr(entity, "__tablename__", "unknown")
        result: dict[str, Any] = {}

        # Load field definitions
        field_defs_map = await self._load_field_definitions(
            entity_type=entity_type,
            integration_type=integration_type,
        )

        # Get external fields for this integration
        external_fields = entity.external_fields.get(integration_type, {})

        # Process each field definition
        for field_name, field_def in field_defs_map.items():
            # Only include OUTBOUND and BIDIRECTIONAL fields
            if field_def.sync_direction not in (
                SyncDirection.OUTBOUND,
                SyncDirection.BIDIRECTIONAL,
            ):
                continue

            # Get value from external_fields
            if field_name in external_fields:
                value = external_fields[field_name]
                # Map to external field name
                if field_def.external_field_id:
                    result[field_def.external_field_id] = value

        return result

    async def resolve_conflict(
        self,
        local_value: Any,
        external_value: Any,
        resolution: ConflictResolution,
        local_updated_at: datetime | None = None,
        external_updated_at: datetime | None = None,
    ) -> tuple[Any, str]:
        """Resolve conflict between local and external values.

        Implements different conflict resolution strategies based on
        ConflictResolution enum.

        Args:
            local_value: Current local value
            external_value: Incoming external value
            resolution: Conflict resolution strategy
            local_updated_at: Timestamp of local value's last update.
                Typically use entity.updated_at for this value.
            external_updated_at: Timestamp of external value's last update.
                This should come from the external system's last_modified
                timestamp, usually provided in the sync payload from the
                integration (e.g., Salesforce's SystemModstamp field,
                HubSpot's hs_lastmodifieddate property).

        Returns:
            Tuple of (winning_value, decision_reason)

        Note:
            For NEWEST_WINS resolution:
            - If both timestamps are provided, the more recent value wins
            - If timestamps are missing, defaults to external value
            - It's the caller's responsibility to provide accurate timestamps
              from both systems for reliable conflict resolution

        Example:
            >>> value, reason = await sync_service.resolve_conflict(
            ...     local_value="Local",
            ...     external_value="External",
            ...     resolution=ConflictResolution.NEWEST_WINS,
            ...     local_updated_at=entity.updated_at,
            ...     external_updated_at=external_payload.get("last_modified")
            ... )
        """
        if resolution == ConflictResolution.EXTERNAL_WINS:
            return external_value, "External value wins per policy"

        if resolution == ConflictResolution.LOCAL_WINS:
            return local_value, "Local value wins per policy"

        if resolution == ConflictResolution.NEWEST_WINS:
            # Compare timestamps if available
            if local_updated_at and external_updated_at:
                if external_updated_at > local_updated_at:
                    return external_value, "External value is more recent"
                return local_value, "Local value is more recent"
            # No timestamps available, default to external
            return external_value, "No timestamps available, defaulting to external"

        if resolution == ConflictResolution.MANUAL:
            # Manual resolution required - return external but flag for review
            return external_value, "Manual review required for conflict resolution"

        # Unknown resolution strategy - default to external
        return external_value, f"Unknown resolution strategy: {resolution}"  # type: ignore[unreachable]
