"""Integration mixin for models that sync with external systems.

Provides a marker mixin and query methods for models that participate
in external system synchronization. Does NOT add columns to models -
all sync data is stored in the SyncRecord table.

Example:
    >>> class Contact(ActorPattern, IntegrationMixin):
    ...     __tablename__ = "contacts"
    ...     name = Field(str, required=True)
    ...
    >>> # Get sync record for an entity
    >>> contact = await contact_service.get(db, contact_id)
    >>> sync_record = await contact.get_sync_record(db, connection_id)
    >>> if sync_record:
    ...     print(f"Synced via {sync_record.connection_id}: {sync_record.external_id}")
    ...
    >>> # Create sync record
    >>> sync_record = await contact.set_sync_record(db, connection_id, "PROJ-123")
    ...
    >>> # Reverse lookup: find entity by external ID
    >>> contact = await Contact.find_by_external_id(db, connection_id, "PROJ-123")
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Self

from sqlalchemy import select

if TYPE_CHECKING:
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession

    from pattern_stack.atoms.integrations.models import SyncRecord


class IntegrationMixin:
    """Marker mixin for models that sync with external systems.

    This mixin:
    - Indicates that a model participates in external sync
    - Provides async methods to query/manage SyncRecord entries
    - Does NOT add any columns to the model

    The entity_type is derived from the class name, and entity_id
    from the model's `id` attribute (assumed to be a UUID).
    """

    # Type hint for id attribute (assumed to exist on BasePattern)
    id: UUID

    async def get_sync_record(
        self,
        db: AsyncSession,
        connection_id: UUID | None = None,
    ) -> SyncRecord | None:
        """Get the sync record for this entity.

        Args:
            db: Database session
            connection_id: Optional connection ID to filter by.
                          If None, returns the first sync record found.

        Returns:
            SyncRecord if entity has been synced, None otherwise
        """
        from pattern_stack.atoms.integrations.models import SyncRecord

        entity_type = self.__class__.__name__
        stmt = select(SyncRecord).where(
            SyncRecord.entity_type == entity_type,
            SyncRecord.entity_id == self.id,
        )
        if connection_id is not None:
            stmt = stmt.where(SyncRecord.connection_id == connection_id)

        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def set_sync_record(
        self,
        db: AsyncSession,
        connection_id: UUID,
        external_id: str,
        *,
        status: str = "pending",
        job_id: UUID | None = None,
    ) -> SyncRecord:
        """Create or update the sync record for this entity.

        If a sync record already exists for this entity and connection,
        it will be updated. Otherwise, a new record will be created.

        Args:
            db: Database session
            connection_id: Connection UUID this sync is through
            external_id: ID in the external system
            status: Initial sync status (default: 'pending')
            job_id: Optional job ID for traceability

        Returns:
            The created or updated SyncRecord
        """
        from pattern_stack.atoms.integrations.models import SyncRecord

        entity_type = self.__class__.__name__

        # Check for existing record for this specific connection
        existing = await self.get_sync_record(db, connection_id=connection_id)

        if existing:
            # Update existing record
            existing.external_id = external_id  # type: ignore[assignment]
            existing.status = status  # type: ignore[assignment]
            existing.last_job_id = job_id  # type: ignore[assignment]
            if status == "synced":
                existing.synced_at = datetime.now(UTC)  # type: ignore[assignment]
                existing.error_count = 0  # type: ignore[assignment]
                existing.last_error = None  # type: ignore[assignment]
            return existing

        # Create new record
        sync_record = SyncRecord(
            entity_type=entity_type,
            entity_id=self.id,
            connection_id=connection_id,
            external_id=external_id,
            status=status,
            last_job_id=job_id,
        )
        if status == "synced":
            sync_record.synced_at = datetime.now(UTC)  # type: ignore[assignment]

        db.add(sync_record)
        return sync_record

    async def mark_synced(
        self,
        db: AsyncSession,
        connection_id: UUID,
        *,
        job_id: UUID | None = None,
    ) -> SyncRecord | None:
        """Mark the entity as successfully synced via a specific connection.

        Updates the sync record status to 'synced' and clears error state.

        Args:
            db: Database session
            connection_id: The connection through which sync occurred
            job_id: Optional job ID for traceability

        Returns:
            Updated SyncRecord, or None if no sync record for this connection exists
        """
        sync_record = await self.get_sync_record(db, connection_id=connection_id)
        if not sync_record:
            return None

        sync_record.status = "synced"  # type: ignore[assignment]
        sync_record.synced_at = datetime.now(UTC)  # type: ignore[assignment]
        sync_record.last_error = None  # type: ignore[assignment]
        sync_record.error_count = 0  # type: ignore[assignment]
        if job_id:
            sync_record.last_job_id = job_id  # type: ignore[assignment]

        return sync_record

    async def mark_sync_error(
        self,
        db: AsyncSession,
        connection_id: UUID,
        error: str,
        *,
        job_id: UUID | None = None,
    ) -> SyncRecord | None:
        """Mark the entity as having a sync error via a specific connection.

        Updates the sync record status to 'error' and records the error.

        Args:
            db: Database session
            connection_id: The connection through which sync was attempted
            error: Error message
            job_id: Optional job ID for traceability

        Returns:
            Updated SyncRecord, or None if no sync record for this connection exists
        """
        sync_record = await self.get_sync_record(db, connection_id=connection_id)
        if not sync_record:
            return None

        sync_record.status = "error"  # type: ignore[assignment]
        sync_record.last_error = error  # type: ignore[assignment]
        sync_record.error_count += 1  # type: ignore[assignment]
        if job_id:
            sync_record.last_job_id = job_id  # type: ignore[assignment]

        return sync_record

    async def clear_sync_record(self, db: AsyncSession, connection_id: UUID) -> bool:
        """Remove the sync record for this entity and connection.

        Args:
            db: Database session
            connection_id: The connection whose sync record should be removed

        Returns:
            True if a record was deleted, False if none existed
        """
        sync_record = await self.get_sync_record(db, connection_id=connection_id)
        if sync_record:
            await db.delete(sync_record)
            await db.flush()  # Ensure delete is persisted
            return True
        return False

    @classmethod
    async def find_by_external_id(
        cls,
        db: AsyncSession,
        connection_id: UUID,
        external_id: str,
    ) -> Self | None:
        """Find an entity by its external system ID.

        Performs a reverse lookup: given a connection and external ID,
        finds the local entity that maps to it.

        Args:
            db: Database session
            connection_id: Connection UUID this sync is through
            external_id: ID in the external system

        Returns:
            The entity if found, None otherwise
        """
        from pattern_stack.atoms.integrations.models import SyncRecord

        entity_type = cls.__name__

        # Find sync record
        stmt = select(SyncRecord).where(
            SyncRecord.entity_type == entity_type,
            SyncRecord.connection_id == connection_id,
            SyncRecord.external_id == external_id,
        )
        result = await db.execute(stmt)
        sync_record = result.scalar_one_or_none()

        if not sync_record:
            return None

        # Load the actual entity
        entity_stmt = select(cls).where(cls.id == sync_record.entity_id)  # type: ignore[arg-type]
        entity_result = await db.execute(entity_stmt)
        return entity_result.scalar_one_or_none()

    @property
    def is_integration_enabled(self) -> bool:
        """Check if this model class supports integration.

        Always returns True for models with IntegrationMixin.
        Useful for runtime checks.
        """
        return True
