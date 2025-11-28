"""Field definition router factory.

This module provides a router factory function that creates FastAPI routers
for managing custom field definitions on entities.
"""

from collections.abc import AsyncGenerator, Callable, Coroutine, Sequence
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable
from uuid import UUID

if TYPE_CHECKING:
    from enum import Enum

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.data.session import get_db
from pattern_stack.atoms.fields.models import FieldDefinition
from pattern_stack.atoms.fields.registry import FieldRegistry
from pattern_stack.atoms.fields.schemas import (
    ExtendedColumnMetadataResponse,
    FieldDefinitionCreate,
    FieldDefinitionResponse,
    FieldDefinitionUpdate,
)

# Type alias for database dependency - uses ... to allow dependencies with optional params
DbDependency = Callable[..., AsyncGenerator[AsyncSession, None]]

# Type alias for auth dependency - returns a user-like object
AuthDependency = Callable[..., Coroutine[Any, Any, Any]]


@runtime_checkable
class AuthUser(Protocol):
    """Protocol for authenticated user objects.

    Auth dependency should return an object with at least an `id` attribute.
    Optionally can have `org_id` for organization-scoped fields.
    """

    id: UUID

    @property
    def org_id(self) -> UUID | None:
        """Organization ID (optional)."""
        ...


def create_field_router(
    entity_type: str,
    prefix: str = "/fields",
    tags: Sequence[str] | None = None,
    db_dependency: DbDependency | None = None,
    model_class: type | None = None,
    auth_dependency: AuthDependency | None = None,
) -> APIRouter:
    """Create a field definition router for an entity type.

    Creates endpoints:
    - GET {prefix}/ - List field definitions
    - POST {prefix}/ - Create field definition
    - GET {prefix}/{field_id} - Get field definition
    - PATCH {prefix}/{field_id} - Update field definition
    - DELETE {prefix}/{field_id} - Deactivate field definition
    - GET {prefix}/metadata - Get extended column metadata (system + custom)

    Example:
        >>> from pattern_stack.atoms.api.routers.fields import create_field_router
        >>>
        >>> # Basic usage (uses Pattern Stack's default get_db):
        >>> accounts_fields_router = create_field_router("account", prefix="/accounts/fields")
        >>> app.include_router(accounts_fields_router)
        >>>
        >>> # With custom database dependency (for testcontainers, multi-tenant, etc.):
        >>> from my_app.database import get_db as my_get_db
        >>> router = create_field_router("account", db_dependency=my_get_db)
        >>>
        >>> # With model_class for static field introspection:
        >>> from my_app.features.accounts.models import Account
        >>> router = create_field_router(
        ...     "account",
        ...     prefix="/accounts/fields",
        ...     model_class=Account,  # Enables system field metadata
        ... )
        >>>
        >>> # With auth dependency for automatic user context in /metadata:
        >>> from my_app.auth import get_current_user
        >>> router = create_field_router(
        ...     "account",
        ...     prefix="/accounts/fields",
        ...     auth_dependency=get_current_user,  # Resolves source_id from user
        ... )

    Args:
        entity_type: The entity type these fields apply to (e.g., "account")
        prefix: URL prefix for the routes
        tags: OpenAPI tags for documentation
        db_dependency: Optional custom database session dependency. If not provided,
            uses Pattern Stack's default get_db which reads from DATABASE_URL env var.
            Useful for applications with custom database configuration, testcontainers,
            or multi-tenant setups.
        model_class: Optional model class for static field introspection. When provided,
            the /metadata endpoint will include system fields from column.info['ui']
            metadata in addition to custom field definitions.
        auth_dependency: Optional authentication dependency. When provided, the /metadata
            endpoint will resolve source_id (org_id) and user_id from the authenticated
            user's context automatically. The user object should have:
            - id: UUID (required) - used for user-specific fields
            - org_id: UUID (optional) - used for organization fields
            When not provided, source_id is required as a query parameter for backwards
            compatibility.

    Returns:
        Configured FastAPI router
    """
    # Use provided dependency or fall back to Pattern Stack's default
    _get_db = db_dependency if db_dependency is not None else get_db
    # Capture model_class in closure for use in metadata endpoint
    _model_class = model_class
    # Capture auth_dependency in closure for use in metadata endpoint
    _auth_dependency = auth_dependency
    # Convert Sequence to list for APIRouter
    # Cast is safe since str is a subtype of str | Enum
    router_tags: list[str | Enum] = (
        list(tags) if tags is not None else [f"{entity_type}-fields"]
    )
    router = APIRouter(prefix=prefix, tags=router_tags)

    @router.get("/", response_model=list[FieldDefinitionResponse])
    async def list_field_definitions(
        source_type: str | None = None,
        source_id: str | None = None,
        is_active: bool = True,
        db: AsyncSession = Depends(_get_db),
    ) -> list[FieldDefinitionResponse]:
        """List field definitions for this entity type.

        Args:
            source_type: Filter by source type (org, user, external)
            source_id: Filter by source ID
            is_active: Filter by active status (default: True)
            db: Database session

        Returns:
            List of field definitions
        """
        # Build query
        stmt = select(FieldDefinition).where(FieldDefinition.entity_type == entity_type)

        if source_type is not None:
            stmt = stmt.where(FieldDefinition.source_type == source_type)

        if source_id is not None:
            try:
                source_uuid = UUID(source_id)
                stmt = stmt.where(FieldDefinition.source_id == source_uuid)
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid source_id format: {e}",
                ) from e

        stmt = stmt.where(FieldDefinition.is_active == is_active)
        stmt = stmt.order_by(FieldDefinition.display_order)

        result = await db.execute(stmt)
        field_defs = result.scalars().all()

        return [FieldDefinitionResponse.model_validate(fd) for fd in field_defs]

    @router.post(
        "/", response_model=FieldDefinitionResponse, status_code=status.HTTP_201_CREATED
    )
    async def create_field_definition(
        data: FieldDefinitionCreate,
        db: AsyncSession = Depends(_get_db),
    ) -> FieldDefinitionResponse:
        """Create a new field definition.

        Args:
            data: Field definition creation data
            db: Database session

        Returns:
            Created field definition

        Raises:
            HTTPException: If entity_type doesn't match or constraint violated
        """
        # Validate entity_type matches
        if data.entity_type != entity_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"entity_type must be '{entity_type}', got '{data.entity_type}'",
            )

        # Convert UIMetadataSchema to dict for storage, excluding None values
        ui_metadata_dict = (
            data.ui_metadata.model_dump(exclude_none=True)
            if data.ui_metadata is not None
            else {}
        )

        # Create field definition
        field_def = FieldDefinition(
            source_type=data.source_type.value,
            source_id=data.source_id,
            entity_type=data.entity_type,
            field_name=data.field_name,
            field_type=data.field_type.value,
            ui_metadata=ui_metadata_dict,
            required=data.required,
            choices=data.choices,
            validation_rules=data.validation_rules,
            default_value=data.default_value,
            display_order=data.display_order,
            visibility=data.visibility,
            external_field_id=data.external_field_id,
            integration_type=data.integration_type,
            sync_direction=data.sync_direction.value if data.sync_direction else None,
        )

        db.add(field_def)

        try:
            await db.commit()
            await db.refresh(field_def)
        except IntegrityError:
            await db.rollback()
            # Sanitize error - don't expose SQL details to clients
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A field named '{data.field_name}' already exists for entity "
                f"'{entity_type}' with the same source",
            ) from None

        return FieldDefinitionResponse.model_validate(field_def)

    # Helper function to extract user context from auth user object
    def _extract_user_context(current_user: Any) -> tuple[UUID | None, UUID | None]:
        """Extract org_id (source) and user_id from authenticated user.

        Args:
            current_user: User object from auth dependency

        Returns:
            Tuple of (source_uuid/org_id, user_uuid)
        """
        user_uuid: UUID | None = None
        source_uuid: UUID | None = None

        # Extract user_id from authenticated user (always available)
        if hasattr(current_user, "id"):
            user_uuid = current_user.id

        # Extract org_id from authenticated user if available
        # Support various attribute names for organization
        for attr_name in ("org_id", "organization_id", "tenant_id"):
            if hasattr(current_user, attr_name):
                org_id_attr = getattr(current_user, attr_name)
                if org_id_attr is not None:
                    source_uuid = org_id_attr
                    break

        return source_uuid, user_uuid

    # Core metadata fetching logic (shared between auth and non-auth endpoints)
    async def _fetch_metadata(
        source_uuid: UUID | None,
        user_uuid: UUID | None,
        integration_types: str | None,
        view: str,
        db: AsyncSession,
    ) -> ExtendedColumnMetadataResponse:
        """Fetch extended metadata with given context.

        Args:
            source_uuid: Organization UUID for org fields
            user_uuid: User UUID for user-specific fields
            integration_types: Comma-separated integration types
            view: View context
            db: Database session

        Returns:
            Extended column metadata response
        """
        # Parse integration_types
        integration_list = None
        if integration_types:
            integration_list = [t.strip() for t in integration_types.split(",")]

        # Create registry and get effective fields
        registry = FieldRegistry(db)

        # Use _model_class from closure (captured from create_field_router args)
        # If not provided, we can only return custom fields
        if _model_class is None:
            # Without model_class, we can only return custom fields
            result: dict[str, Any] = {
                "columns": [],
                "entity": entity_type,
                "view": view,
                "version": "1.0",
                "by_source": {
                    "system": [],
                    "org": [],
                    "user": [],
                    "external": {},
                },
            }

            # Load custom fields directly
            from pattern_stack.atoms.fields.types import SourceType

            # Get org fields if source_uuid is available
            if source_uuid is not None:
                org_stmt = (
                    select(FieldDefinition)
                    .where(FieldDefinition.entity_type == entity_type)
                    .where(FieldDefinition.source_type == SourceType.ORG)
                    .where(FieldDefinition.source_id == source_uuid)
                    .where(FieldDefinition.is_active == True)  # noqa: E712
                    .order_by(FieldDefinition.display_order)
                )
                org_result = await db.execute(org_stmt)
                org_fields = [
                    {**fd.to_column_metadata(), "source": "org"}
                    for fd in org_result.scalars().all()
                ]
                result["by_source"]["org"] = org_fields
                result["columns"].extend(org_fields)

            # Get user fields if user_uuid provided
            if user_uuid is not None:
                user_stmt = (
                    select(FieldDefinition)
                    .where(FieldDefinition.entity_type == entity_type)
                    .where(FieldDefinition.source_type == SourceType.USER)
                    .where(FieldDefinition.source_id == user_uuid)
                    .where(FieldDefinition.is_active == True)  # noqa: E712
                    .order_by(FieldDefinition.display_order)
                )
                user_result = await db.execute(user_stmt)
                user_fields = [
                    {**fd.to_column_metadata(), "source": "user"}
                    for fd in user_result.scalars().all()
                ]
                result["by_source"]["user"] = user_fields
                result["columns"].extend(user_fields)

            # Get external fields if integration_types provided and source_uuid available
            if integration_list and source_uuid is not None:
                external_dict: dict[str, list[dict[str, Any]]] = {}
                for integration_type in integration_list:
                    ext_stmt = (
                        select(FieldDefinition)
                        .where(FieldDefinition.entity_type == entity_type)
                        .where(FieldDefinition.source_type == SourceType.EXTERNAL)
                        .where(FieldDefinition.source_id == source_uuid)
                        .where(FieldDefinition.integration_type == integration_type)
                        .where(FieldDefinition.is_active == True)  # noqa: E712
                        .order_by(FieldDefinition.display_order)
                    )
                    ext_result = await db.execute(ext_stmt)
                    ext_fields = [
                        {**fd.to_column_metadata(), "source": "external"}
                        for fd in ext_result.scalars().all()
                    ]
                    if ext_fields:
                        external_dict[integration_type] = ext_fields
                        result["columns"].extend(ext_fields)
                result["by_source"]["external"] = external_dict

            return ExtendedColumnMetadataResponse(**result)

        # If _model_class is provided, use the registry for unified metadata
        # Note: source_uuid may be None here if auth is configured but user has no org
        # FieldRegistry.get_effective_fields requires source_id, so we need a fallback
        if source_uuid is None:
            # Without source_id, we can only return system fields from model_class
            # Return the basic result with just system fields
            from pattern_stack.atoms.fields.utils import get_system_fields

            system_fields = get_system_fields(_model_class, view=view)
            fallback_result: dict[str, Any] = {
                "columns": system_fields.copy(),
                "entity": entity_type,
                "view": view,
                "version": "1.0",
                "by_source": {
                    "system": system_fields,
                    "org": [],
                    "user": [],
                    "external": {},
                },
            }

            # Still add user fields if we have user_uuid
            if user_uuid is not None:
                from pattern_stack.atoms.fields.types import SourceType

                user_stmt = (
                    select(FieldDefinition)
                    .where(FieldDefinition.entity_type == entity_type)
                    .where(FieldDefinition.source_type == SourceType.USER)
                    .where(FieldDefinition.source_id == user_uuid)
                    .where(FieldDefinition.is_active == True)  # noqa: E712
                    .order_by(FieldDefinition.display_order)
                )
                user_result = await db.execute(user_stmt)
                user_fields = [
                    {**fd.to_column_metadata(), "source": "user"}
                    for fd in user_result.scalars().all()
                ]
                fallback_result["by_source"]["user"] = user_fields
                fallback_result["columns"].extend(user_fields)

            return ExtendedColumnMetadataResponse(**fallback_result)

        metadata = await registry.get_effective_fields(
            model_class=_model_class,
            source_id=source_uuid,
            user_id=user_uuid,
            integration_types=integration_list,
            view=view,
        )

        return ExtendedColumnMetadataResponse(**metadata)

    # Note: /metadata must be defined BEFORE /{field_id} to avoid path collision
    # Create different endpoint depending on whether auth_dependency is provided
    if _auth_dependency is not None:
        # Auth-aware endpoint - source_id and user_id resolved from user context
        @router.get("/metadata", response_model=ExtendedColumnMetadataResponse)
        async def get_extended_metadata_auth(
            source_id: str | None = None,
            user_id: str | None = None,
            integration_types: str | None = None,
            view: str = "list",
            db: AsyncSession = Depends(_get_db),
            current_user: Any = Depends(_auth_dependency),
        ) -> ExtendedColumnMetadataResponse:
            """Get extended column metadata including custom fields (authenticated).

            Uses FieldRegistry to aggregate system fields and custom field definitions.
            System field introspection (from column.info['ui'] metadata) is only available
            when a model_class was provided during router creation via create_field_router().

            Authentication is required. The user's org_id and user_id are automatically
            extracted from the authenticated user context. Query parameters can override
            these values if provided.

            Args:
                source_id: Organization ID (optional, defaults to user's org_id)
                user_id: User ID for user-specific fields (optional, defaults to user's id)
                integration_types: Comma-separated list of integration types (optional)
                view: View context (default: "list")
                db: Database session
                current_user: Authenticated user from auth dependency

            Returns:
                Extended column metadata with custom fields grouped by source

            Raises:
                HTTPException: If source_id or user_id format is invalid
            """
            # Extract context from authenticated user
            auth_source_uuid, auth_user_uuid = _extract_user_context(current_user)

            # Start with auth-derived values
            source_uuid = auth_source_uuid
            user_uuid = auth_user_uuid

            # Override with explicit query params if provided
            if source_id is not None:
                try:
                    source_uuid = UUID(source_id)
                except ValueError as e:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Invalid source_id format: {e}",
                    ) from e

            if user_id is not None:
                try:
                    user_uuid = UUID(user_id)
                except ValueError as e:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Invalid user_id format: {e}",
                    ) from e

            return await _fetch_metadata(
                source_uuid=source_uuid,
                user_uuid=user_uuid,
                integration_types=integration_types,
                view=view,
                db=db,
            )

    else:
        # Non-auth endpoint - source_id is required query param (backwards compatible)
        @router.get("/metadata", response_model=ExtendedColumnMetadataResponse)
        async def get_extended_metadata(
            source_id: str,
            user_id: str | None = None,
            integration_types: str | None = None,
            view: str = "list",
            db: AsyncSession = Depends(_get_db),
        ) -> ExtendedColumnMetadataResponse:
            """Get extended column metadata including custom fields.

            Uses FieldRegistry to aggregate system fields and custom field definitions.
            System field introspection (from column.info['ui'] metadata) is only available
            when a model_class was provided during router creation via create_field_router().

            Args:
                source_id: Organization ID (required)
                user_id: User ID for user-specific fields (optional)
                integration_types: Comma-separated list of integration types (optional)
                view: View context (default: "list")
                db: Database session

            Returns:
                Extended column metadata with custom fields grouped by source

            Raises:
                HTTPException: If source_id or user_id format is invalid
            """
            # Parse source_id (required)
            try:
                source_uuid = UUID(source_id)
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid source_id format: {e}",
                ) from e

            # Parse user_id if provided
            user_uuid = None
            if user_id is not None:
                try:
                    user_uuid = UUID(user_id)
                except ValueError as e:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Invalid user_id format: {e}",
                    ) from e

            return await _fetch_metadata(
                source_uuid=source_uuid,
                user_uuid=user_uuid,
                integration_types=integration_types,
                view=view,
                db=db,
            )

    @router.get("/{field_id}", response_model=FieldDefinitionResponse)
    async def get_field_definition(
        field_id: str,
        db: AsyncSession = Depends(_get_db),
    ) -> FieldDefinitionResponse:
        """Get a specific field definition.

        Args:
            field_id: Field definition ID
            db: Database session

        Returns:
            Field definition

        Raises:
            HTTPException: If field not found or invalid ID format
        """
        try:
            field_uuid = UUID(field_id)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid field_id format: {e}",
            ) from e

        stmt = (
            select(FieldDefinition)
            .where(FieldDefinition.id == field_uuid)
            .where(FieldDefinition.entity_type == entity_type)
        )

        result = await db.execute(stmt)
        field_def = result.scalar_one_or_none()

        if field_def is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Field definition {field_id} not found",
            )

        return FieldDefinitionResponse.model_validate(field_def)

    @router.patch("/{field_id}", response_model=FieldDefinitionResponse)
    async def update_field_definition(
        field_id: str,
        data: FieldDefinitionUpdate,
        db: AsyncSession = Depends(_get_db),
    ) -> FieldDefinitionResponse:
        """Update a field definition.

        Args:
            field_id: Field definition ID
            data: Field definition update data
            db: Database session

        Returns:
            Updated field definition

        Raises:
            HTTPException: If field not found or invalid ID format
        """
        try:
            field_uuid = UUID(field_id)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid field_id format: {e}",
            ) from e

        stmt = (
            select(FieldDefinition)
            .where(FieldDefinition.id == field_uuid)
            .where(FieldDefinition.entity_type == entity_type)
        )

        result = await db.execute(stmt)
        field_def = result.scalar_one_or_none()

        if field_def is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Field definition {field_id} not found",
            )

        # Update only provided fields
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            # UIMetadataSchema is already serialized to dict by model_dump
            setattr(field_def, field, value)

        await db.commit()
        await db.refresh(field_def)

        return FieldDefinitionResponse.model_validate(field_def)

    @router.delete("/{field_id}", status_code=status.HTTP_204_NO_CONTENT)
    async def deactivate_field_definition(
        field_id: str,
        db: AsyncSession = Depends(_get_db),
    ) -> None:
        """Deactivate (soft delete) a field definition.

        Args:
            field_id: Field definition ID
            db: Database session

        Raises:
            HTTPException: If field not found or invalid ID format
        """
        try:
            field_uuid = UUID(field_id)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid field_id format: {e}",
            ) from e

        stmt = (
            select(FieldDefinition)
            .where(FieldDefinition.id == field_uuid)
            .where(FieldDefinition.entity_type == entity_type)
        )

        result = await db.execute(stmt)
        field_def = result.scalar_one_or_none()

        if field_def is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Field definition {field_id} not found",
            )

        # Soft delete by setting is_active to False
        field_def.is_active = False
        await db.commit()

    return router
