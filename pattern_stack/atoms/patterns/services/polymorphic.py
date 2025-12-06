"""PolymorphicService - Base service for type-discriminated models.

Design Philosophy:
    - Single table with type discriminator field
    - Type-specific Pydantic schemas for validation
    - All schemas belong to same feature (no isolation violation)
    - Maintains BaseService lifecycle events
    - Supports both explicit methods and dynamic dispatch

Transaction Semantics:
    - create_typed() commits by default (like BaseService.create())
    - Emits lifecycle events when Pattern.emit_lifecycle_events is True
    - Rollback on IntegrityError with helpful error messages

Usage Example:
    >>> class ActivityService(PolymorphicService[Activity, None, None]):
    ...     model = Activity
    ...     type_schemas = {
    ...         "voice": VoiceActivityCreate,
    ...         "email": EmailActivityCreate,
    ...     }
    ...
    ...     async def create_voice(self, db, data):
    ...         return await self.create_typed(db, "voice", data)
"""

# mypy: disable-error-code="type-var,redundant-cast"
# Note: Disabled mypy errors due to SQLAlchemy BaseService type constraints
# The BaseService generic constraints conflict with our TypeVar usage pattern

from typing import Any, ClassVar, TypeVar, cast

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.patterns.services import BaseService

ModelT = TypeVar("ModelT")
CreateSchemaT = TypeVar("CreateSchemaT", bound=BaseModel)
UpdateSchemaT = TypeVar("UpdateSchemaT", bound=BaseModel)


class PolymorphicService(BaseService[ModelT, CreateSchemaT, UpdateSchemaT]):
    """Base service for models with type discriminator field.

    Extends BaseService to support multiple type-specific creation schemas
    while maintaining lifecycle event emission and validation.

    Attributes:
        type_schemas: Mapping of discriminator values to Pydantic schemas
        type_field: Name of the discriminator field (default: "type")

    Example:
        >>> class ActivityService(PolymorphicService[Activity, None, None]):
        ...     model = Activity
        ...     type_schemas = {
        ...         "voice": VoiceActivityCreate,
        ...         "text": TextActivityCreate,
        ...     }
        ...
        ...     async def create_voice(self, db, data):
        ...         return await self.create_typed(db, "voice", data)
    """

    # Subclass must define this mapping
    type_schemas: ClassVar[dict[str, type[BaseModel]]] = {}

    # Discriminator field name (override if different)
    type_field: ClassVar[str] = "type"

    async def create_typed(
        self,
        db: AsyncSession,
        type_value: str,
        data: dict[str, Any] | BaseModel,
    ) -> ModelT:
        """Create entity with type-specific schema validation.

        Emits a lifecycle event ({entity}.created) after successful creation
        if Pattern.emit_lifecycle_events is True (default).

        Args:
            db: Database session
            type_value: Discriminator value ("voice", "email", etc.)
            data: Raw dict or pre-validated Pydantic schema

        Returns:
            Created model instance with lifecycle events emitted

        Raises:
            ValueError: If type_value not registered in type_schemas or type mismatch
            ValidationError: If data doesn't match type schema
            IntegrityError: If database constraints are violated
        """
        # Validate type is supported
        if type_value not in self.type_schemas:
            raise ValueError(
                f"Unknown type '{type_value}'. Supported types: {list(self.type_schemas.keys())}"
            )

        # Get type-specific schema
        schema_class = self.type_schemas[type_value]

        # Validate data against schema and enforce type safety
        if isinstance(data, dict):
            # Check for type mismatch if type_field is already in data
            if self.type_field in data:
                existing_type = data[self.type_field]
                if existing_type != type_value:
                    raise ValueError(
                        f"Type mismatch: data has {self.type_field}='{existing_type}' "
                        f"but type_value='{type_value}'"
                    )
            validated_data = schema_class(**data)
        elif isinstance(data, BaseModel):
            # Ensure the model is the correct schema type
            if not isinstance(data, schema_class):
                raise TypeError(
                    f"Schema type mismatch: expected {schema_class.__name__} for type '{type_value}', "
                    f"got {type(data).__name__}"
                )
            validated_data = data
        else:
            raise TypeError(
                f"Expected dict or {schema_class.__name__}, got {type(data).__name__}"
            )

        # Convert to dict for model creation
        model_data = validated_data.model_dump()

        # Ensure discriminator field is set
        if self.type_field not in model_data:
            model_data[self.type_field] = type_value

        # Create model instance
        instance = self.model(**model_data)

        # Validate if model has validate() method
        if hasattr(instance, "validate"):
            instance.validate()

        # Ensure reference number if supported
        if hasattr(instance, "ensure_reference_number"):
            await instance.ensure_reference_number(db)

        # Add to session
        db.add(instance)

        # Commit and handle errors (same pattern as BaseService.create())
        try:
            await db.commit()
            await db.refresh(instance)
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

        # Emit lifecycle event (same pattern as BaseService.create())
        if self._should_emit_lifecycle_events(instance):
            from datetime import UTC, datetime

            from pattern_stack.atoms.patterns.context import get_current_user_id
            from pattern_stack.atoms.shared.events import EventCategory, EventData

            # Get entity name for event type
            entity = (
                getattr(instance.Pattern, "entity", self.model.__name__.lower())
                if hasattr(instance, "Pattern")
                else self.model.__name__.lower()
            )

            event_data = EventData(
                event_category=EventCategory.LIFECYCLE,
                event_type=f"{entity}.created",
                entity_type=self.model.__name__,
                entity_id=instance.id,  # type: ignore[attr-defined]
                user_id=get_current_user_id(),
                metadata={
                    "snapshot": self._get_entity_snapshot(instance),
                    "type": type_value,  # Include discriminator value
                },
                timestamp=datetime.now(UTC),
            )

            await self._emit_lifecycle_event(event_data)

        return cast("ModelT", instance)

    async def bulk_create_typed(
        self,
        db: AsyncSession,
        items: list[tuple[str, dict[str, Any] | BaseModel]],
        suppress_events: bool = False,
    ) -> list[ModelT]:
        """Create multiple entities in one transaction with type-specific validation.

        Each item is validated against its type-specific schema before creation.
        All items are created in a single transaction - if any validation or
        creation fails, the entire operation is rolled back.

        Args:
            db: Database session
            items: List of (type_value, data) tuples
            suppress_events: If True, skip lifecycle event emissions (default False)

        Returns:
            List of created model instances

        Raises:
            ValueError: If any type_value not registered or type mismatch
            ValidationError: If any data doesn't match its type schema
            IntegrityError: If database constraints are violated
        """
        if not items:
            return []

        # Validate all items and create instances
        instances: list[ModelT] = []
        type_values: list[str] = []

        for type_value, data in items:
            # Validate type is supported
            if type_value not in self.type_schemas:
                raise ValueError(
                    f"Unknown type '{type_value}'. Supported types: {list(self.type_schemas.keys())}"
                )

            # Get type-specific schema
            schema_class = self.type_schemas[type_value]

            # Validate data against schema
            if isinstance(data, dict):
                # Check for type mismatch if type_field is already in data
                if self.type_field in data:
                    existing_type = data[self.type_field]
                    if existing_type != type_value:
                        raise ValueError(
                            f"Type mismatch: data has {self.type_field}='{existing_type}' "
                            f"but type_value='{type_value}'"
                        )
                validated_data = schema_class(**data)
            elif isinstance(data, BaseModel):
                if not isinstance(data, schema_class):
                    raise TypeError(
                        f"Schema type mismatch: expected {schema_class.__name__} for type '{type_value}', "
                        f"got {type(data).__name__}"
                    )
                validated_data = data
            else:
                raise TypeError(
                    f"Expected dict or {schema_class.__name__}, got {type(data).__name__}"
                )

            # Convert to dict for model creation
            model_data = validated_data.model_dump()

            # Ensure discriminator field is set
            if self.type_field not in model_data:
                model_data[self.type_field] = type_value

            # Create model instance
            instance = self.model(**model_data)

            # Validate if model has validate() method
            if hasattr(instance, "validate"):
                instance.validate()

            # Ensure reference number if supported
            if hasattr(instance, "ensure_reference_number"):
                await instance.ensure_reference_number(db)

            instances.append(cast("ModelT", instance))
            type_values.append(type_value)

        # Add all instances to session
        db.add_all(instances)

        # Commit and handle errors
        try:
            await db.commit()
            for instance in instances:
                await db.refresh(instance)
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
            for instance, type_value in zip(instances, type_values):
                if self._should_emit_lifecycle_events(instance):
                    from datetime import UTC, datetime

                    from pattern_stack.atoms.patterns.context import get_current_user_id
                    from pattern_stack.atoms.shared.events import (
                        EventCategory,
                        EventData,
                    )

                    entity = (
                        getattr(instance.Pattern, "entity", self.model.__name__.lower())
                        if hasattr(instance, "Pattern")
                        else self.model.__name__.lower()
                    )

                    event_data = EventData(
                        event_category=EventCategory.LIFECYCLE,
                        event_type=f"{entity}.created",
                        entity_type=self.model.__name__,
                        entity_id=instance.id,  # type: ignore[attr-defined]
                        user_id=get_current_user_id(),
                        metadata={
                            "snapshot": self._get_entity_snapshot(instance),
                            "type": type_value,
                        },
                        timestamp=datetime.now(UTC),
                    )

                    await self._emit_lifecycle_event(event_data)

        return instances

    async def list_by_type(
        self,
        db: AsyncSession,
        type_value: str,
        offset: int = 0,
        limit: int = 100,
        filters: dict[str, Any] | None = None,
        exclude_deleted: bool = True,
    ) -> tuple[list[ModelT], int]:
        """List entities filtered by discriminator type with pagination.

        Args:
            db: Database session
            type_value: Discriminator value to filter by
            offset: Number of records to skip
            limit: Maximum records to return
            filters: Optional additional filter criteria as field:value pairs
            exclude_deleted: Whether to exclude soft-deleted records

        Returns:
            Tuple of (entities list, total count)

        Raises:
            ValueError: If type_value not registered in type_schemas
        """
        # Validate type is supported
        if type_value not in self.type_schemas:
            raise ValueError(
                f"Unknown type '{type_value}'. Supported types: {list(self.type_schemas.keys())}"
            )

        # Build base query with type filter
        query = select(self.model).where(
            getattr(self.model, self.type_field) == type_value
        )
        count_query = (
            select(func.count())
            .select_from(self.model)
            .where(getattr(self.model, self.type_field) == type_value)
        )

        # Apply additional filters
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

        # Default ordering - newest first if created_at exists
        if hasattr(self.model, "created_at"):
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

    async def count_by_type(
        self,
        db: AsyncSession,
        type_value: str,
        **filters: Any,
    ) -> int:
        """Count entities of a specific type matching filters.

        Args:
            db: Database session
            type_value: Discriminator value to filter by
            **filters: Field filters to apply

        Returns:
            Number of matching entities

        Raises:
            ValueError: If type_value not registered in type_schemas
        """
        # Validate type is supported
        if type_value not in self.type_schemas:
            raise ValueError(
                f"Unknown type '{type_value}'. Supported types: {list(self.type_schemas.keys())}"
            )

        query = (
            select(func.count())
            .select_from(self.model)
            .where(getattr(self.model, self.type_field) == type_value)
        )

        # Apply filters
        for field_name, value in filters.items():
            if hasattr(self.model, field_name):
                query = query.where(getattr(self.model, field_name) == value)

        # Exclude soft-deleted by default
        if hasattr(self.model, "deleted_at"):
            deleted_at = self.model.deleted_at  # type: ignore[attr-defined]
            query = query.where(deleted_at.is_(None))

        result = await db.execute(query)
        return result.scalar() or 0

    async def get_all_by_type(
        self,
        db: AsyncSession,
        type_value: str,
        exclude_deleted: bool = True,
    ) -> list[ModelT]:
        """Get all entities of a specific type without pagination.

        Use with caution - can return large result sets.

        Args:
            db: Database session
            type_value: Discriminator value to filter by
            exclude_deleted: Whether to exclude soft-deleted records

        Returns:
            List of all matching entities

        Raises:
            ValueError: If type_value not registered in type_schemas
        """
        # Validate type is supported
        if type_value not in self.type_schemas:
            raise ValueError(
                f"Unknown type '{type_value}'. Supported types: {list(self.type_schemas.keys())}"
            )

        # Build query with type filter
        query = select(self.model).where(
            getattr(self.model, self.type_field) == type_value
        )

        # Exclude soft-deleted records
        if exclude_deleted and hasattr(self.model, "deleted_at"):
            deleted_at = self.model.deleted_at  # type: ignore[attr-defined]
            query = query.where(deleted_at.is_(None))

        # Default ordering - newest first if created_at exists
        if hasattr(self.model, "created_at"):
            created_at = self.model.created_at  # type: ignore[attr-defined]
            query = query.order_by(created_at.desc())

        # Execute query
        result = await db.execute(query)
        return list(result.scalars().all())

    def validate_type(self, type_value: str, data: dict[str, Any]) -> BaseModel:
        """Validate data against type-specific schema without creating.

        Useful for API endpoints that want to validate before committing.

        Args:
            type_value: Discriminator value
            data: Data to validate

        Returns:
            Validated Pydantic schema instance

        Raises:
            ValueError: If type_value not registered
            ValidationError: If data doesn't match schema
        """
        if type_value not in self.type_schemas:
            raise ValueError(
                f"Unknown type '{type_value}'. Supported types: {list(self.type_schemas.keys())}"
            )

        schema_class = self.type_schemas[type_value]
        return schema_class(**data)

    def get_supported_types(self) -> list[str]:
        """Get list of supported discriminator values.

        Returns:
            List of registered type values
        """
        return list(self.type_schemas.keys())

    def get_schema_for_type(self, type_value: str) -> type[BaseModel]:
        """Get Pydantic schema class for a type.

        Args:
            type_value: Discriminator value

        Returns:
            Pydantic schema class

        Raises:
            ValueError: If type_value not registered
        """
        if type_value not in self.type_schemas:
            raise ValueError(
                f"Unknown type '{type_value}'. Supported types: {list(self.type_schemas.keys())}"
            )
        return self.type_schemas[type_value]
