"""Service generation for EventPattern models.

This module generates service classes for EventPattern models with
CRUD operations and state transition methods.
"""

import builtins
import types
from typing import (
    TYPE_CHECKING,
    Any,
    Generic,
    Protocol,
    TypeVar,
    runtime_checkable,
)
from uuid import UUID, uuid4

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.shared.events import EventCategory, EventData, get_event_system

if TYPE_CHECKING:
    from datetime import datetime


@runtime_checkable
class EventProtocol(Protocol):
    """Protocol defining the interface for EventPattern models."""

    id: UUID
    state: str
    reference_number: str
    created_at: "datetime"
    updated_at: "datetime"
    deleted_at: "datetime | None"

    def transition_to(self, target_state: str) -> None:
        """Transition to a new state."""
        ...

    def soft_delete(self) -> None:
        """Soft delete the entity."""
        ...


T = TypeVar("T", bound=EventProtocol)


class EventService(Generic[T]):
    """Base service class for EventPattern models.

    Provides CRUD operations and state transition methods for
    EventPattern-based models.
    """

    model: type[T]

    def __init__(self, model: type[T] | None = None):
        """Initialize the service with a model class."""
        if model:
            self.model = model

    @staticmethod
    def _resolve_data(data: Any, kwargs: dict[str, Any]) -> dict[str, Any]:
        """Resolve data from a Pydantic model, dict, or kwargs.

        Args:
            data: A Pydantic BaseModel, dict, or None
            kwargs: Additional keyword arguments

        Returns:
            Merged dictionary of resolved data
        """
        if isinstance(data, BaseModel):
            resolved = data.model_dump(exclude_none=True)
        elif isinstance(data, dict):
            resolved = dict(data)
        elif data is None:
            resolved = {}
        else:
            raise TypeError(
                f"data must be a Pydantic BaseModel, dict, or None, got {type(data).__name__}"
            )
        resolved.update(kwargs)
        return resolved

    async def create(self, db: AsyncSession, data: Any = None, /, **kwargs: Any) -> T:
        """Create a new entity.

        Args:
            db: Database session
            data: Entity data as a Pydantic BaseModel or dict (optional)
            **kwargs: Entity data as keyword arguments

        Returns:
            Created entity instance
        """
        resolved = self._resolve_data(data, kwargs)
        instance = self.model(**resolved)

        # Ensure reference number is generated before saving
        if hasattr(instance, "ensure_reference_number"):
            await instance.ensure_reference_number(db)

        db.add(instance)
        await db.commit()
        await db.refresh(instance)
        return instance

    async def get(self, db: AsyncSession, id: UUID) -> T | None:
        """Get an entity by ID.

        Args:
            db: Database session
            id: Entity ID

        Returns:
            Entity instance or None if not found
        """
        stmt = select(self.model).where(self.model.id == id)  # type: ignore[arg-type]
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def list(
        self,
        db: AsyncSession,
        filters: dict[str, Any] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[T]:
        """List entities with optional filters.

        Args:
            db: Database session
            filters: Optional filter criteria
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            List of entity instances
        """
        stmt = select(self.model)

        # Apply filters
        if filters:
            for key, value in filters.items():
                if hasattr(self.model, key):
                    stmt = stmt.where(getattr(self.model, key) == value)

        # Apply soft delete filter by default
        if hasattr(self.model, "deleted_at"):
            stmt = stmt.where(self.model.deleted_at.is_(None))  # type: ignore[union-attr]

        # Apply pagination
        stmt = stmt.limit(limit).offset(offset)

        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def update(
        self, db: AsyncSession, id: UUID, data: Any = None, /, **kwargs: Any
    ) -> T | None:
        """Update an entity.

        Args:
            db: Database session
            id: Entity ID
            data: Fields to update as a Pydantic BaseModel or dict (optional)
            **kwargs: Fields to update as keyword arguments

        Returns:
            Updated entity instance or None if not found
        """
        resolved = self._resolve_data(data, kwargs)
        instance = await self.get(db, id)
        if not instance:
            return None

        for key, value in resolved.items():
            if hasattr(instance, key):
                setattr(instance, key, value)

        await db.commit()
        await db.refresh(instance)
        return instance

    async def delete(self, db: AsyncSession, id: UUID, soft: bool = True) -> bool:
        """Delete an entity.

        Args:
            db: Database session
            id: Entity ID
            soft: If True, perform soft delete; otherwise hard delete

        Returns:
            True if deleted, False if not found
        """
        instance = await self.get(db, id)
        if not instance:
            return False

        if soft and hasattr(instance, "soft_delete"):
            instance.soft_delete()
            await db.commit()
        else:
            await db.delete(instance)
            await db.commit()

        return True

    async def transition_state(
        self,
        db: AsyncSession,
        id: UUID,
        target_state: str,
        metadata: dict[str, Any] | None = None,
        reason: str | None = None,
        broadcast_override: bool | None = None,
    ) -> T | None:
        """Transition an entity to a new state with metadata and broadcast control.

        Args:
            db: Database session
            id: Entity ID
            target_state: Target state name
            metadata: Additional context for the transition
            reason: Human-readable reason for transition
            broadcast_override: Explicitly control broadcasting
                               (e.g., False for bulk operations)

        Returns:
            Updated entity instance or None if not found
        """
        instance = await self.get(db, id)
        if not instance:
            return None

        # Attach temporary attributes for event emission
        if metadata:
            instance._transition_metadata = metadata  # type: ignore[attr-defined]

        if reason:
            if not hasattr(instance, "_transition_metadata"):
                instance._transition_metadata = {}  # type: ignore[attr-defined]
            instance._transition_metadata["reason"] = reason  # type: ignore[attr-defined]

        if broadcast_override is not None:
            instance._broadcast_override = broadcast_override  # type: ignore[attr-defined]

        try:
            # Perform transition (will use temporary attributes)
            instance.transition_to(target_state)
        finally:
            # Clean up temporary attributes
            if hasattr(instance, "_transition_metadata"):
                delattr(instance, "_transition_metadata")
            if hasattr(instance, "_broadcast_override"):
                delattr(instance, "_broadcast_override")

        await db.commit()
        await db.refresh(instance)
        return instance

    async def bulk_transition(
        self,
        db: AsyncSession,
        ids: builtins.list[UUID],
        target_state: str,
        reason: str = "Bulk operation",
    ) -> builtins.list[T]:
        """Bulk transition with suppressed broadcasting.

        Args:
            db: Database session
            ids: List of entity IDs to transition
            target_state: Target state for all entities
            reason: Reason for the bulk operation

        Returns:
            List of successfully transitioned entities
        """
        results = []

        for id in ids:
            result = await self.transition_state(
                db,
                id,
                target_state,
                metadata={"bulk_operation": True, "total_count": len(ids)},
                reason=reason,
                broadcast_override=False,  # Suppress during bulk
            )
            if result:
                results.append(result)

        # Single notification for entire bulk operation
        if results:
            event_system = get_event_system()
            await event_system.broadcast(
                EventData(
                    event_category=EventCategory.UI,
                    event_type="bulk_operation.completed",
                    entity_type=self.model.__name__,
                    entity_id=uuid4(),  # Generate placeholder UUID for bulk operation
                    metadata={
                        "operation": f"bulk_{target_state}",
                        "success_count": len(results),
                        "total_count": len(ids),
                        "entity_type": self.model.__name__,
                        "is_bulk_operation": True,
                    },
                )
            )

        await db.commit()
        return results


def generate_event_service(model_class: type) -> type:
    """Generate a service class for an EventPattern model.

    This function creates a service class with CRUD operations and
    state transition methods based on the model's Pattern configuration.

    Args:
        model_class: The EventPattern model class

    Returns:
        Generated service class
    """
    # Get pattern configuration
    pattern_config = getattr(model_class, "Pattern", None)

    # Create service class
    class_name = f"{model_class.__name__}Service"

    # Build method dictionary
    methods = {}

    # Add state transition methods if state machine is defined
    if pattern_config and hasattr(pattern_config, "states"):
        states = pattern_config.states

        # Create a method for each possible transition
        for _current_state, transitions in states.items():
            for target_state in transitions:
                # Generate method name (e.g., confirm, check_in)
                method_name = target_state

                # Skip if method already exists
                if method_name in methods:
                    continue

                # Create the transition method
                async def make_transition(
                    self: Any,
                    db: AsyncSession,
                    id: UUID,
                    _target: str = target_state,  # Capture target_state in closure
                ) -> Any:
                    """Auto-generated state transition method."""
                    return await self.transition_state(db, id, _target)

                # Set proper docstring
                make_transition.__doc__ = f"Transition entity to {target_state} state."
                make_transition.__name__ = method_name

                methods[method_name] = make_transition

    # Create the service class using types.new_class
    def create_class(
        name: str,
        bases: tuple[type, ...],
        kwds: dict[str, Any],
        methods: dict[str, Any] = methods,
        model: type = model_class,
    ) -> None:
        """Helper to create the class with proper namespace."""
        for key, value in methods.items():
            kwds[key] = value
        kwds["model"] = model
        kwds["__module__"] = model.__module__
        kwds["__doc__"] = f"Auto-generated service for {model.__name__} model."

    # Note: We need to pass EventService without the generic parameter
    # and handle the typing separately
    service_class = types.new_class(
        class_name,
        (EventService,),
        exec_body=lambda ns: create_class(class_name, (EventService,), ns),
    )

    # Set the generic type parameter
    service_class.__orig_bases__ = (EventService[model_class],)  # type: ignore[attr-defined, valid-type]

    return service_class
