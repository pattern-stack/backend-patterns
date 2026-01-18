"""Sync endpoint router factory.

This module provides a router factory function that creates FastAPI routers
for sync status and trigger endpoints exposed by SyncCapability.
"""

from collections.abc import AsyncGenerator, Callable, Sequence
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.data.session import get_db
from pattern_stack.atoms.integrations.types import SyncStatus

if TYPE_CHECKING:
    from enum import Enum

    from pattern_stack.atoms.capabilities.sync import SyncCapability


# Type alias for database dependency
DbDependency = Callable[..., AsyncGenerator[AsyncSession, None]]


class SyncStatusResponse(BaseModel):
    """Response model for sync status of an entity with a provider.

    Attributes:
        provider: Provider name (e.g., "linear", "jira")
        external_id: ID in the external system (None if not synced)
        status: Current sync status
        synced_at: Last successful sync timestamp
        last_error: Most recent error message (if any)
        error_count: Number of consecutive failures
    """

    provider: str
    external_id: str | None = None
    status: str
    synced_at: datetime | None = None
    last_error: str | None = None
    error_count: int = 0

    model_config = {"from_attributes": True}


class SyncStatusListResponse(BaseModel):
    """Response model for sync status with all providers.

    Attributes:
        entity_id: The local entity's ID
        entity_type: The entity type name
        protocols: List of protocol names bound to this entity
        providers: Sync status for each configured provider
    """

    entity_id: UUID
    entity_type: str
    protocols: list[str]
    providers: list[SyncStatusResponse]


class TriggerSyncRequest(BaseModel):
    """Request model for triggering a manual sync.

    Attributes:
        provider: Optional specific provider to sync with (None for all)
        protocol: Optional specific protocol to sync (None for all)
        force: Force sync even if entity hasn't changed
    """

    provider: str | None = None
    protocol: str | None = None
    force: bool = False


class TriggerSyncResponse(BaseModel):
    """Response model for sync trigger result.

    Attributes:
        message: Status message
        jobs_queued: Number of sync jobs queued
        providers: List of providers that will be synced
    """

    message: str
    jobs_queued: int
    providers: list[str]


def create_sync_router(
    entity_type: str,
    capability: "SyncCapability",
    prefix: str = "",
    tags: Sequence[str] | None = None,
    db_dependency: DbDependency | None = None,
) -> APIRouter:
    """Create a sync router for an entity type.

    Creates endpoints:
    - GET /{entity_id}/sync-status - Get sync status with all providers
    - POST /{entity_id}/sync - Trigger manual sync

    Example:
        >>> from pattern_stack.atoms.capabilities import SyncCapability
        >>> from pattern_stack.atoms.capabilities.routers import create_sync_router
        >>> from pattern_stack.atoms.integrations.protocols import TaskProtocol
        >>>
        >>> capability = SyncCapability(bindings={TaskProtocol: ["linear"]})
        >>> router = create_sync_router("Task", capability)
        >>> app.include_router(router, prefix="/tasks")

    Args:
        entity_type: The entity type name (e.g., "Task", "Contact")
        capability: The SyncCapability instance with configuration
        prefix: URL prefix for the routes (default: "")
        tags: OpenAPI tags for documentation
        db_dependency: Optional custom database session dependency

    Returns:
        Configured FastAPI router
    """
    # Use provided dependency or fall back to Pattern Stack's default
    _get_db = db_dependency if db_dependency is not None else get_db

    # Capture capability config in closure
    _providers = capability.providers
    _protocols = [p.__name__ for p in capability.protocols]
    _bindings = capability.bindings
    _entity_type = entity_type

    # Convert Sequence to list for APIRouter
    router_tags: list[str | Enum] = (
        list(tags) if tags is not None else [f"{entity_type.lower()}-sync"]
    )
    router = APIRouter(prefix=prefix, tags=router_tags)

    @router.get("/{entity_id}/sync-status", response_model=SyncStatusListResponse)
    async def get_sync_status(
        entity_id: UUID,
        provider: str | None = Query(None, description="Filter to specific provider"),
        db: AsyncSession = Depends(_get_db),
    ) -> SyncStatusListResponse:
        """Get sync status for an entity with all configured providers.

        Returns the current synchronization state between the local entity
        and each external provider it's configured to sync with.

        Args:
            entity_id: ID of the entity to check
            provider: Optional filter to specific provider
            db: Database session

        Returns:
            Sync status with each provider

        Raises:
            HTTPException: If provider is not configured for this entity
        """
        # Import here to avoid circular imports
        from sqlalchemy import select

        from pattern_stack.atoms.integrations.models import SyncRecord

        # Validate provider filter if provided
        if provider is not None and provider not in _providers:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Provider {provider!r} is not configured for {_entity_type}. "
                f"Available: {_providers}",
            )

        providers_to_check = [provider] if provider else _providers
        provider_statuses = []

        for prov in providers_to_check:
            # Query sync records for this entity via connections of this provider type
            # Phase 4a: SyncRecord now uses connection_id, so we join with Connection
            from pattern_stack.atoms.integrations.models import Connection

            # Find sync records through connections of this provider type
            stmt = (
                select(SyncRecord)
                .join(Connection, SyncRecord.connection_id == Connection.id)
                .where(
                    SyncRecord.entity_type == _entity_type,
                    SyncRecord.entity_id == entity_id,
                    Connection.provider_type == prov,
                )
            )
            result = await db.execute(stmt)
            sync_record = result.scalar_one_or_none()

            if sync_record:
                provider_statuses.append(
                    SyncStatusResponse(
                        provider=prov,
                        external_id=sync_record.external_id,
                        status=sync_record.status,
                        synced_at=sync_record.synced_at,
                        last_error=sync_record.last_error,
                        error_count=sync_record.error_count,
                    )
                )
            else:
                # No sync record - entity not yet synced with this provider
                provider_statuses.append(
                    SyncStatusResponse(
                        provider=prov,
                        external_id=None,
                        status=SyncStatus.PENDING.value,
                        synced_at=None,
                        last_error=None,
                        error_count=0,
                    )
                )

        return SyncStatusListResponse(
            entity_id=entity_id,
            entity_type=_entity_type,
            protocols=_protocols,
            providers=provider_statuses,
        )

    @router.post("/{entity_id}/sync", response_model=TriggerSyncResponse)
    async def trigger_sync(
        entity_id: UUID,
        request: TriggerSyncRequest | None = None,
        db: AsyncSession = Depends(_get_db),
    ) -> TriggerSyncResponse:
        """Trigger a manual sync for an entity.

        Queues sync jobs for the specified provider(s). Use this to
        force synchronization outside the normal automatic sync flow.

        Args:
            entity_id: ID of the entity to sync
            request: Optional sync options (provider filter, force flag)
            db: Database session

        Returns:
            Information about queued sync jobs

        Raises:
            HTTPException: If provider is not configured for this entity
        """
        request = request or TriggerSyncRequest()

        # Validate provider filter if provided
        if request.provider is not None and request.provider not in _providers:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Provider {request.provider!r} is not configured for {_entity_type}. "
                f"Available: {_providers}",
            )

        # Determine which providers to sync
        if request.provider:
            providers_to_sync = [request.provider]
        elif request.protocol:
            # Find providers for the specified protocol
            protocol_class = next(
                (p for p in _bindings if p.__name__ == request.protocol), None
            )
            if protocol_class is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Protocol {request.protocol!r} is not configured for {_entity_type}. "
                    f"Available: {_protocols}",
                )
            providers_to_sync = _bindings.get(protocol_class, [])
        else:
            providers_to_sync = list(_providers)

        # Import here to avoid circular imports
        from pattern_stack.atoms.integrations.constants import DEFAULTS
        from pattern_stack.atoms.jobs import get_job_queue

        queue = get_job_queue()
        jobs_queued = 0

        for prov in providers_to_sync:
            # Queue outbound sync job
            await queue.enqueue(
                job_type=DEFAULTS.JOB_TYPE_SYNC_OUTBOUND,
                payload={
                    "entity_type": _entity_type,
                    "entity_id": str(entity_id),
                    "provider": prov,
                    "force": request.force,
                    "triggered_by": "manual",
                },
            )
            jobs_queued += 1

        return TriggerSyncResponse(
            message=f"Sync triggered for {_entity_type} {entity_id}",
            jobs_queued=jobs_queued,
            providers=providers_to_sync,
        )

    return router


# Backward compatibility alias
create_integration_router = create_sync_router
