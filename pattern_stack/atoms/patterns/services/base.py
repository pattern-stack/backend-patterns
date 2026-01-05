"""Base service class for Pattern Stack models.

This module provides a generic base service class that implements standard
CRUD operations for any Pattern Stack model. It uses generics to provide
type safety and works with Pydantic schemas for validation.
"""

from typing import TYPE_CHECKING, Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.data.database import Base

if TYPE_CHECKING:
    from pattern_stack.atoms.shared.events.types import EventData

# Type variables for generic model and schema types
ModelT = TypeVar("ModelT", bound=Base)
CreateSchemaT = TypeVar("CreateSchemaT", bound=BaseModel)
UpdateSchemaT = TypeVar("UpdateSchemaT", bound=BaseModel)


class BaseService(Generic[ModelT, CreateSchemaT, UpdateSchemaT]):
    """Base service class providing standard CRUD operations.

    This class implements common data operations for Pattern Stack models,
    including create, read, update, delete, and list operations. It uses
    generic types to ensure type safety and works with Pydantic schemas
    for input validation.

    Example:
        class UserService(BaseService[User, UserCreate, UserUpdate]):
            model = User

            # Add custom methods as needed
            async def get_by_email(self, db: AsyncSession, email: str):
                result = await db.execute(
                    select(self.model).where(self.model.email == email)
                )
                return result.scalar_one_or_none()
    """

    # The model class this service operates on
    model: type[ModelT]  # Will be set by subclasses

    async def create(
        self,
        db: AsyncSession,
        data: CreateSchemaT,
    ) -> ModelT:
        """Create a new entity.

        Emits a lifecycle event ({entity}.created) after successful creation
        if Pattern.emit_lifecycle_events is True (default).

        Args:
            db: Database session
            data: Creation data validated by Pydantic schema

        Returns:
            Created entity instance

        Raises:
            IntegrityError: If database constraints are violated
            ValueError: If reference number generation fails
        """
        # Convert Pydantic schema to dict, excluding unset values
        obj_data = data.model_dump(exclude_unset=True)

        # Create model instance
        obj = self.model(**obj_data)

        # Ensure reference number if supported
        if hasattr(obj, "ensure_reference_number"):
            await obj.ensure_reference_number(db)

        # Add to session
        db.add(obj)

        try:
            await db.commit()
            await db.refresh(obj)
        except IntegrityError as e:
            await db.rollback()
            # Handle common constraint violations
            error_msg = str(e).lower()
            if "reference_number" in error_msg:
                raise ValueError(
                    "Failed to generate unique reference number. Please retry."
                ) from e
            if "unique" in error_msg or "duplicate" in error_msg:
                raise ValueError(
                    f"A {self.model.__name__} with these values already exists."
                ) from e
            raise

        # Emit lifecycle event
        if self._should_emit_lifecycle_events(obj):
            from datetime import UTC, datetime

            from pattern_stack.atoms.patterns.context import get_current_user_id
            from pattern_stack.atoms.shared.events import EventCategory, EventData

            # Get entity name for event type
            entity = (
                getattr(obj.Pattern, "entity", self.model.__name__.lower())
                if hasattr(obj, "Pattern")
                else self.model.__name__.lower()
            )

            event_data = EventData(
                event_category=EventCategory.LIFECYCLE,
                event_type=f"{entity}.created",
                entity_type=self.model.__name__,
                entity_id=obj.id,  # type: ignore[attr-defined]
                user_id=get_current_user_id(),
                metadata={"snapshot": self._get_entity_snapshot(obj)},
                timestamp=datetime.now(UTC),
            )

            await self._emit_lifecycle_event(event_data)

        return obj

    async def bulk_create(
        self,
        db: AsyncSession,
        items: list[CreateSchemaT],
        suppress_events: bool = False,
    ) -> list[ModelT]:
        """Create multiple entities in a single transaction.

        Args:
            db: Database session
            items: List of creation schemas
            suppress_events: If True, skip lifecycle event emissions (default False)

        Returns:
            List of created entities

        Raises:
            ValueError: If database constraints are violated
        """
        if not items:
            return []

        objects = [self.model(**item.model_dump(exclude_unset=True)) for item in items]

        for obj in objects:
            if hasattr(obj, "ensure_reference_number"):
                await obj.ensure_reference_number(db)

        db.add_all(objects)

        try:
            await db.commit()
            for obj in objects:
                await db.refresh(obj)
        except IntegrityError as e:
            await db.rollback()
            error_msg = str(e).lower()
            if "reference_number" in error_msg:
                raise ValueError(
                    "Failed to generate unique reference number. Please retry."
                ) from e
            if "unique" in error_msg or "duplicate" in error_msg:
                raise ValueError(
                    f"A {self.model.__name__} with these values already exists."
                ) from e
            raise

        # Emit lifecycle events for each created entity (unless suppressed)
        if not suppress_events:
            for obj in objects:
                if self._should_emit_lifecycle_events(obj):
                    from datetime import UTC, datetime

                    from pattern_stack.atoms.patterns.context import get_current_user_id
                    from pattern_stack.atoms.shared.events import (
                        EventCategory,
                        EventData,
                    )

                    entity = (
                        getattr(obj.Pattern, "entity", self.model.__name__.lower())
                        if hasattr(obj, "Pattern")
                        else self.model.__name__.lower()
                    )

                    event_data = EventData(
                        event_category=EventCategory.LIFECYCLE,
                        event_type=f"{entity}.created",
                        entity_type=self.model.__name__,
                        entity_id=obj.id,  # type: ignore[attr-defined]
                        user_id=get_current_user_id(),
                        metadata={"snapshot": self._get_entity_snapshot(obj)},
                        timestamp=datetime.now(UTC),
                    )

                    await self._emit_lifecycle_event(event_data)

        return objects

    async def get(
        self,
        db: AsyncSession,
        id: UUID,
    ) -> ModelT | None:
        """Get entity by ID.

        Args:
            db: Database session
            id: Entity UUID

        Returns:
            Entity if found, None otherwise
        """
        obj = await db.get(self.model, id)
        # In async contexts, accessing expired attributes outside an awaited
        # load triggers MissingGreenlet. Ensure the instance is fully
        # refreshed so attribute access doesn't perform implicit IO.
        if obj is not None:
            await db.refresh(obj)
        return obj

    async def get_by_field(
        self,
        db: AsyncSession,
        field_name: str,
        field_value: Any,
    ) -> ModelT | None:
        """Get entity by a specific field value.

        Args:
            db: Database session
            field_name: Name of the field to search by
            field_value: Value to search for

        Returns:
            Entity if found, None otherwise

        Raises:
            AttributeError: If field doesn't exist on model
        """
        if not hasattr(self.model, field_name):
            raise AttributeError(f"{self.model.__name__} has no field '{field_name}'")

        result = await db.execute(
            select(self.model).where(getattr(self.model, field_name) == field_value)
        )
        return result.scalar_one_or_none()

    async def update(
        self,
        db: AsyncSession,
        id: UUID,
        data: UpdateSchemaT,
    ) -> ModelT:
        """Update entity.

        Emits a lifecycle event ({entity}.updated) after successful update
        if Pattern.emit_lifecycle_events is True (default) and fields changed.

        Args:
            db: Database session
            id: Entity UUID
            data: Fields to update

        Returns:
            Updated entity

        Raises:
            ValueError: If entity not found
            IntegrityError: If update violates constraints
        """
        obj = await self.get(db, id)
        if not obj:
            raise ValueError(f"{self.model.__name__} not found")

        # Track which fields are changing (before/after comparison)
        update_dict = data.model_dump(exclude_unset=True)
        fields_changed: list[str] = []

        for field, new_value in update_dict.items():
            if hasattr(obj, field):
                old_value = getattr(obj, field)
                if old_value != new_value:
                    fields_changed.append(field)
                setattr(obj, field, new_value)

        # Update timestamp if model has it
        if hasattr(obj, "updated_at"):
            obj.updated_at = func.now()

        try:
            await db.commit()
            await db.refresh(obj)
        except IntegrityError as e:
            await db.rollback()
            raise ValueError(f"Update failed: {e!s}") from e

        # Emit lifecycle event only if fields actually changed
        if fields_changed and self._should_emit_lifecycle_events(obj):
            from datetime import UTC, datetime

            from pattern_stack.atoms.patterns.context import get_current_user_id
            from pattern_stack.atoms.shared.events import EventCategory, EventData

            # Get entity name for event type
            entity = (
                getattr(obj.Pattern, "entity", self.model.__name__.lower())
                if hasattr(obj, "Pattern")
                else self.model.__name__.lower()
            )

            event_data = EventData(
                event_category=EventCategory.LIFECYCLE,
                event_type=f"{entity}.updated",
                entity_type=self.model.__name__,
                entity_id=obj.id,  # type: ignore[attr-defined]
                user_id=get_current_user_id(),
                metadata={"fields_changed": fields_changed},
                timestamp=datetime.now(UTC),
            )

            await self._emit_lifecycle_event(event_data)

        return obj

    async def bulk_update(
        self,
        db: AsyncSession,
        updates: list[tuple[UUID, UpdateSchemaT]],
        suppress_events: bool = False,
    ) -> list[ModelT]:
        """Update multiple entities in a single transaction.

        Args:
            db: Database session
            updates: List of (id, update schema) tuples
            suppress_events: If True, skip lifecycle event emissions (default False)

        Returns:
            List of updated entities

        Raises:
            ValueError: If any entity is not found or update violates constraints
        """
        if not updates:
            return []

        objects: list[ModelT] = []
        changes_per_object: list[list[str]] = []

        for obj_id, data in updates:
            obj = await self.get(db, obj_id)
            if not obj:
                raise ValueError(f"{self.model.__name__} not found")

            # Track which fields are changing
            update_dict = data.model_dump(exclude_unset=True)
            fields_changed: list[str] = []

            for field, new_value in update_dict.items():
                if hasattr(obj, field):
                    old_value = getattr(obj, field)
                    if old_value != new_value:
                        fields_changed.append(field)
                    setattr(obj, field, new_value)

            if hasattr(obj, "updated_at"):
                obj.updated_at = func.now()

            objects.append(obj)
            changes_per_object.append(fields_changed)

        try:
            await db.commit()
            for obj in objects:
                await db.refresh(obj)
        except IntegrityError as e:
            await db.rollback()
            raise ValueError(f"Bulk update failed: {e!s}") from e

        # Emit lifecycle events for each updated entity (unless suppressed)
        if not suppress_events:
            for obj, fields_changed in zip(objects, changes_per_object):
                # Only emit if fields actually changed
                if fields_changed and self._should_emit_lifecycle_events(obj):
                    from datetime import UTC, datetime

                    from pattern_stack.atoms.patterns.context import get_current_user_id
                    from pattern_stack.atoms.shared.events import (
                        EventCategory,
                        EventData,
                    )

                    entity = (
                        getattr(obj.Pattern, "entity", self.model.__name__.lower())
                        if hasattr(obj, "Pattern")
                        else self.model.__name__.lower()
                    )

                    event_data = EventData(
                        event_category=EventCategory.LIFECYCLE,
                        event_type=f"{entity}.updated",
                        entity_type=self.model.__name__,
                        entity_id=obj.id,  # type: ignore[attr-defined]
                        user_id=get_current_user_id(),
                        metadata={"fields_changed": fields_changed},
                        timestamp=datetime.now(UTC),
                    )

                    await self._emit_lifecycle_event(event_data)

        return objects

    async def delete(
        self,
        db: AsyncSession,
        id: UUID,
        soft: bool = True,
    ) -> bool:
        """Delete entity.

        Emits different lifecycle events based on delete type:
        - Soft delete: {entity}.soft_deleted with metadata {"soft_delete": True, "deleted_at": <timestamp>}
        - Hard delete: {entity}.deleted with metadata {"soft_delete": False, "permanent": True}

        Args:
            db: Database session
            id: Entity UUID
            soft: If True, perform soft delete; otherwise hard delete

        Returns:
            True if deleted, False if not found
        """
        obj = await self.get(db, id)
        if not obj:
            return False

        # Store entity_id before deletion
        entity_id = obj.id  # type: ignore[attr-defined]

        if soft:
            if hasattr(obj, "deleted_at"):
                # Perform soft delete - use Python datetime instead of func.now()
                from datetime import UTC, datetime

                obj.deleted_at = datetime.now(UTC)
            else:
                # Model doesn't support soft delete - raise an error
                # TODO: Implement proper soft delete (BE-61)
                raise ValueError(
                    f"Soft delete requested but {self.model.__name__} does not have a 'deleted_at' field. "
                    f"Either add a 'deleted_at' field to the model or use hard delete (soft=False)."
                )
        else:
            # Hard delete
            await db.delete(obj)

        await db.commit()

        # Refresh object after commit to get actual values (for soft delete)
        if soft:
            await db.refresh(obj)

        # Emit lifecycle event
        if self._should_emit_lifecycle_events(obj):
            from datetime import UTC, datetime

            from pattern_stack.atoms.patterns.context import get_current_user_id
            from pattern_stack.atoms.shared.events import EventCategory, EventData

            # Get entity name for event type
            entity = (
                getattr(obj.Pattern, "entity", self.model.__name__.lower())
                if hasattr(obj, "Pattern")
                else self.model.__name__.lower()
            )

            if soft:
                # Soft delete event
                event_type = f"{entity}.soft_deleted"
                metadata = {
                    "soft_delete": True,
                    "deleted_at": datetime.now(UTC).isoformat(),
                }
            else:
                # Hard delete event
                event_type = f"{entity}.deleted"
                metadata = {
                    "soft_delete": False,
                    "permanent": True,
                }

            event_data = EventData(
                event_category=EventCategory.LIFECYCLE,
                event_type=event_type,
                entity_type=self.model.__name__,
                entity_id=entity_id,
                user_id=get_current_user_id(),
                metadata=metadata,
                timestamp=datetime.now(UTC),
            )

            await self._emit_lifecycle_event(event_data)

        return True

    async def bulk_delete(
        self,
        db: AsyncSession,
        ids: list[UUID],
        soft: bool = True,
        suppress_events: bool = False,
    ) -> int:
        """Delete multiple entities.

        Args:
            db: Database session
            ids: List of entity UUIDs
            soft: If True, perform soft delete; otherwise hard delete
            suppress_events: If True, skip lifecycle event emissions (default False)

        Returns:
            Number of entities deleted

        Raises:
            ValueError: If soft delete requested but model lacks deleted_at field
        """
        if not ids:
            return 0

        if soft and not hasattr(self.model, "deleted_at"):
            raise ValueError(
                f"Soft delete requested but {self.model.__name__} does not have a 'deleted_at' field. "
                f"Either add a 'deleted_at' field to the model or use hard delete (soft=False)."
            )

        deleted_objects: list[tuple[UUID, ModelT]] = []
        deleted = 0

        for obj_id in ids:
            obj = await self.get(db, obj_id)
            if not obj:
                continue

            # Store object before deletion
            deleted_objects.append((obj_id, obj))

            if soft:
                # Perform soft delete - use Python datetime instead of func.now()
                from datetime import UTC, datetime

                obj.deleted_at = datetime.now(UTC)  # type: ignore[attr-defined]
            else:
                await db.delete(obj)
            deleted += 1

        await db.commit()

        # Emit lifecycle events for each deleted entity (unless suppressed)
        if not suppress_events:
            for entity_id, obj in deleted_objects:
                if self._should_emit_lifecycle_events(obj):
                    from datetime import UTC, datetime

                    from pattern_stack.atoms.patterns.context import get_current_user_id
                    from pattern_stack.atoms.shared.events import (
                        EventCategory,
                        EventData,
                    )

                    entity = (
                        getattr(obj.Pattern, "entity", self.model.__name__.lower())
                        if hasattr(obj, "Pattern")
                        else self.model.__name__.lower()
                    )

                    if soft:
                        # Soft delete event
                        event_type = f"{entity}.soft_deleted"
                        metadata = {
                            "soft_delete": True,
                            "deleted_at": datetime.now(UTC).isoformat(),
                        }
                    else:
                        # Hard delete event
                        event_type = f"{entity}.deleted"
                        metadata = {
                            "soft_delete": False,
                            "permanent": True,
                        }

                    event_data = EventData(
                        event_category=EventCategory.LIFECYCLE,
                        event_type=event_type,
                        entity_type=self.model.__name__,
                        entity_id=entity_id,
                        user_id=get_current_user_id(),
                        metadata=metadata,
                        timestamp=datetime.now(UTC),
                    )

                    await self._emit_lifecycle_event(event_data)

        return deleted

    async def list(
        self,
        db: AsyncSession,
        offset: int = 0,
        limit: int = 100,
        filters: dict[str, Any] | None = None,
        order_by: list[str] | None = None,
        exclude_deleted: bool = True,
    ) -> tuple[list[ModelT], int]:
        """List entities with pagination and filtering.

        Args:
            db: Database session
            offset: Number of records to skip
            limit: Maximum records to return
            filters: Optional filter criteria as field:value pairs
            order_by: Optional list of field names for ordering. Prefix with "-" for DESC.
                     Examples: ["name"], ["-created_at"], ["sort_order", "name"]
            exclude_deleted: Whether to exclude soft-deleted records

        Returns:
            Tuple of (entities list, total count)
        """
        # Build base query
        query = select(self.model)
        # Use func.count() without specifying column for generic compatibility
        count_query = select(func.count()).select_from(self.model)

        # Apply filters
        if filters:
            for field_name, value in filters.items():
                if hasattr(self.model, field_name):
                    query = query.where(getattr(self.model, field_name) == value)
                    count_query = count_query.where(
                        getattr(self.model, field_name) == value
                    )

        # Exclude soft-deleted records
        if exclude_deleted and hasattr(self.model, "deleted_at"):
            deleted_at = self.model.deleted_at  # type: ignore[attr-defined]
            query = query.where(deleted_at.is_(None))
            count_query = count_query.where(deleted_at.is_(None))
        # Note: JSON field soft delete is problematic with PostgreSQL
        # TODO: Implement proper soft delete support (BE-61)

        # Apply ordering
        if order_by:
            order_clauses = []
            for field in order_by:
                desc = field.startswith("-")
                field_name = field[1:] if desc else field

                if not hasattr(self.model, field_name):
                    raise ValueError(
                        f"{self.model.__name__} has no field '{field_name}'"
                    )

                column = getattr(self.model, field_name)
                order_clauses.append(column.desc() if desc else column.asc())

            query = query.order_by(*order_clauses)
        elif hasattr(self.model, "created_at"):
            # Default ordering - newest first if created_at exists
            created_at = self.model.created_at  # type: ignore[attr-defined]
            query = query.order_by(created_at.desc())

        # Apply pagination
        query = query.offset(offset).limit(limit)

        # Execute queries
        result = await db.execute(query)
        entities = result.scalars().all()

        total_result = await db.execute(count_query)
        total_count = total_result.scalar() or 0

        return list(entities), total_count

    async def exists(
        self,
        db: AsyncSession,
        **filters: Any,
    ) -> bool:
        """Check if entity exists with given filters.

        Args:
            db: Database session
            **filters: Field filters to check

        Returns:
            True if entity exists, False otherwise
        """
        query = select(func.count()).select_from(self.model)

        for field_name, value in filters.items():
            if hasattr(self.model, field_name):
                query = query.where(getattr(self.model, field_name) == value)

        result = await db.execute(query)
        count = result.scalar() or 0
        return count > 0

    async def count(
        self,
        db: AsyncSession,
        **filters: Any,
    ) -> int:
        """Count entities matching filters.

        Args:
            db: Database session
            **filters: Field filters to apply

        Returns:
            Number of matching entities
        """
        query = select(func.count()).select_from(self.model)

        for field_name, value in filters.items():
            if hasattr(self.model, field_name):
                query = query.where(getattr(self.model, field_name) == value)

        # Exclude soft-deleted by default
        if hasattr(self.model, "deleted_at"):
            deleted_at = self.model.deleted_at  # type: ignore[attr-defined]
            query = query.where(deleted_at.is_(None))

        result = await db.execute(query)
        return result.scalar() or 0

    # ============================================================================
    # Sync Helpers (Electric/TanStack DB Integration)
    # ============================================================================
    #
    # NOTE: These methods are currently Postgres-specific, using pg_current_wal_lsn()
    # to get the Write-Ahead Log position. If we add support for other databases
    # in the future, this should be abstracted into a database-specific adapter.
    #
    # The LSN (Log Sequence Number) is used by Electric to track sync position.
    # When returned to the frontend via API responses, TanStack DB can use it
    # to confirm that an optimistic mutation has been synced.

    async def get_wal_lsn(self, db: AsyncSession) -> int | None:
        """Get current Postgres WAL LSN as numeric value for sync confirmation.

        Call this after commit to get the LSN that Electric will see.
        This enables faster sync confirmation in TanStack DB collections
        compared to timeout-based confirmation.

        Note: This is Postgres-specific. If other databases are supported
        in the future, this method should be abstracted.

        Args:
            db: Database session (after commit)

        Returns:
            LSN as integer (for TanStack DB txid matching), None if unavailable
        """
        try:
            # Convert LSN to numeric by subtracting the zero LSN
            # This gives us a 64-bit integer that TanStack DB can match
            result = await db.execute(
                text("SELECT (pg_current_wal_lsn() - '0/0')::bigint")
            )
            return result.scalar()
        except Exception:
            # Not Postgres, or WAL not available (e.g., in tests)
            return None

    async def create_with_lsn(
        self,
        db: AsyncSession,
        data: CreateSchemaT,
    ) -> tuple[ModelT, int | None]:
        """Create entity and return WAL LSN for sync confirmation.

        Convenience method that combines create() with get_wal_lsn().
        Use this when the API needs to return a txid for Electric sync.

        Args:
            db: Database session
            data: Creation data validated by Pydantic schema

        Returns:
            Tuple of (created entity, LSN as integer or None)

        Raises:
            IntegrityError: If database constraints are violated
            ValueError: If reference number generation fails
        """
        entity = await self.create(db, data)
        lsn = await self.get_wal_lsn(db)
        return entity, lsn

    async def update_with_lsn(
        self,
        db: AsyncSession,
        id: UUID,
        data: UpdateSchemaT,
    ) -> tuple[ModelT, int | None]:
        """Update entity and return WAL LSN for sync confirmation.

        Convenience method that combines update() with get_wal_lsn().
        Use this when the API needs to return a txid for Electric sync.

        Args:
            db: Database session
            id: Entity UUID
            data: Fields to update

        Returns:
            Tuple of (updated entity, LSN as integer or None)

        Raises:
            ValueError: If entity not found
            IntegrityError: If update violates constraints
        """
        entity = await self.update(db, id, data)
        lsn = await self.get_wal_lsn(db)
        return entity, lsn

    async def delete_with_lsn(
        self,
        db: AsyncSession,
        id: UUID,
        soft: bool = True,
    ) -> tuple[bool, int | None]:
        """Delete entity and return WAL LSN for sync confirmation.

        Convenience method that combines delete() with get_wal_lsn().
        Use this when the API needs to return a txid for Electric sync.

        Args:
            db: Database session
            id: Entity UUID
            soft: If True, perform soft delete; otherwise hard delete

        Returns:
            Tuple of (success boolean, LSN as integer or None)
        """
        success = await self.delete(db, id, soft=soft)
        lsn = await self.get_wal_lsn(db)
        return success, lsn

    # ============================================================================
    # Lifecycle Event Tracking
    # ============================================================================

    def _should_emit_lifecycle_events(self, obj: ModelT) -> bool:
        """Check if lifecycle events should be emitted for this entity.

        Checks the Pattern.emit_lifecycle_events configuration.
        Defaults to True if not specified.

        Args:
            obj: The model instance

        Returns:
            True if lifecycle events should be emitted
        """
        if not hasattr(obj, "Pattern"):
            return True  # Default: enabled

        pattern_config = obj.Pattern
        return getattr(pattern_config, "emit_lifecycle_events", True)

    async def _emit_lifecycle_event(
        self,
        event_data: "EventData",
    ) -> None:
        """Emit a lifecycle event to the event store.

        Args:
            event_data: The event data to emit
        """
        from pattern_stack.atoms.shared.events import get_event_store
        from pattern_stack.atoms.shared.logging import get_logger

        event_store = get_event_store()
        logger = get_logger(__name__)

        try:
            await event_store.emit(event_data)
        except Exception as e:
            # Log but don't fail the CRUD operation
            logger.warning(f"Failed to emit lifecycle event: {e}")

    def _get_entity_snapshot(self, obj: ModelT) -> dict[str, Any]:
        """Get a snapshot of entity field values for event metadata.

        Excludes system fields (id, created_at, updated_at, deleted_at).

        Args:
            obj: The model instance

        Returns:
            Dictionary of field names to values
        """
        from pattern_stack.atoms.patterns.base import BasePattern

        snapshot = {}

        # Get all columns from the model's table
        if hasattr(obj.__class__, "__table__"):
            for column in obj.__class__.__table__.columns:
                # Skip system fields
                if column.key in ("id", "created_at", "updated_at", "deleted_at"):
                    continue

                value = getattr(obj, column.key, None)
                if value is not None:
                    # Use BasePattern's serialization if available
                    if isinstance(obj, BasePattern):
                        snapshot[column.key] = BasePattern._serialize_value(value)
                    else:
                        # Simple JSON-compatible types
                        if isinstance(value, (str, int, float, bool)):
                            snapshot[column.key] = value
                        else:
                            snapshot[column.key] = str(value)

        return snapshot
