"""History endpoint router factory.

This module provides a router factory function that creates FastAPI routers
for the history endpoint exposed by HistoryCapability.
"""

from collections.abc import AsyncGenerator, Callable, Sequence
from datetime import datetime
from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.data.session import get_db
from pattern_stack.atoms.shared.events import (
    EventCategory,
    EventFilters,
    get_event_store,
)

if TYPE_CHECKING:
    from enum import Enum

    from pattern_stack.atoms.capabilities.history import HistoryCapability


# Type alias for database dependency
DbDependency = Callable[..., AsyncGenerator[AsyncSession, None]]


class HistoryEventResponse(BaseModel):
    """Response model for a single history event.

    Attributes:
        id: Unique event identifier
        category: Event category ("change" or "state")
        timestamp: When the event occurred
        user_id: ID of user who triggered the event (if known)
        field_name: For change events, the field that changed
        old_value: For change events, the previous value
        new_value: For change events, the new value
        state_from: For state events, the previous state
        state_to: For state events, the new state
    """

    id: UUID
    category: str
    timestamp: datetime
    user_id: UUID | None = None
    field_name: str | None = None
    old_value: Any | None = None
    new_value: Any | None = None
    state_from: str | None = None
    state_to: str | None = None

    model_config = {"from_attributes": True}


class HistoryListResponse(BaseModel):
    """Response model for paginated history list.

    Attributes:
        items: List of history events
        total: Total number of events matching the query
        limit: Maximum number of events returned
        offset: Number of events skipped
    """

    items: list[HistoryEventResponse]
    total: int
    limit: int
    offset: int


def create_history_router(
    entity_type: str,
    capability: "HistoryCapability",
    prefix: str = "/history",
    tags: Sequence[str] | None = None,
    db_dependency: DbDependency | None = None,
) -> APIRouter:
    """Create a history router for an entity type.

    Creates an endpoint:
    - GET {prefix}/ - List history events for an entity

    The endpoint requires an entity_id path parameter which should be
    included when mounting the router (e.g., /orders/{entity_id}/history).

    Example:
        >>> from pattern_stack.atoms.capabilities import HistoryCapability
        >>> from pattern_stack.atoms.capabilities.routers import create_history_router
        >>>
        >>> # Basic usage:
        >>> capability = HistoryCapability()
        >>> router = create_history_router("Order", capability)
        >>> app.include_router(router, prefix="/orders/{entity_id}")
        >>>
        >>> # With custom database dependency:
        >>> from my_app.database import get_db as my_get_db
        >>> router = create_history_router("Order", capability, db_dependency=my_get_db)

    Args:
        entity_type: The entity type name (e.g., "Order", "Product")
        capability: The HistoryCapability instance with configuration
        prefix: URL prefix for the routes (default: "/history")
        tags: OpenAPI tags for documentation
        db_dependency: Optional custom database session dependency

    Returns:
        Configured FastAPI router
    """
    # Use provided dependency or fall back to Pattern Stack's default
    _get_db = db_dependency if db_dependency is not None else get_db

    # Capture capability config in closure
    _track_changes = capability.track_changes
    _track_state = capability.track_state

    # Convert Sequence to list for APIRouter
    router_tags: list[str | Enum] = (
        list(tags) if tags is not None else [f"{entity_type.lower()}-history"]
    )
    router = APIRouter(prefix=prefix, tags=router_tags)

    @router.get("", response_model=HistoryListResponse)
    async def list_history(
        entity_id: UUID,
        since: datetime | None = Query(
            None, description="Filter events after this timestamp"
        ),
        until: datetime | None = Query(
            None, description="Filter events before this timestamp"
        ),
        category: str | None = Query(
            None, description="Filter by category ('change' or 'state')"
        ),
        limit: int = Query(100, ge=1, le=1000, description="Maximum events to return"),
        offset: int = Query(0, ge=0, description="Number of events to skip"),
        db: AsyncSession = Depends(_get_db),
    ) -> HistoryListResponse:
        """List history events for an entity.

        Returns change and state transition events for the specified entity,
        sorted by timestamp (newest first).

        Args:
            entity_id: ID of the entity to get history for
            since: Only return events after this timestamp
            until: Only return events before this timestamp
            category: Filter by 'change' or 'state' category
            limit: Maximum number of events to return (default: 100, max: 1000)
            offset: Number of events to skip for pagination
            db: Database session

        Returns:
            Paginated list of history events

        Raises:
            HTTPException: If category is invalid
        """
        # Validate category if provided
        valid_categories = []
        if _track_changes:
            valid_categories.append("change")
        if _track_state:
            valid_categories.append("state")

        if category is not None and category not in valid_categories:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid category: {category}. Must be one of: {valid_categories}",
            )

        # Get event store (synchronous call)
        event_store = get_event_store()

        # Build list of event categories to query
        categories_to_query: list[EventCategory] = []
        if category is not None:
            # User specified a category
            categories_to_query = [EventCategory(category)]
        else:
            # Query all enabled categories
            if _track_changes:
                categories_to_query.append(EventCategory.CHANGE)
            if _track_state:
                categories_to_query.append(EventCategory.STATE)

        # Query events for each category and combine
        all_events = []
        total_count = 0

        for event_category in categories_to_query:
            # Create filters for this category
            # Note: Don't pass limit/offset here - we apply pagination after
            # combining and sorting results from all categories
            filters = EventFilters(
                event_category=event_category,
                entity_type=entity_type,
                entity_id=entity_id,
                timestamp_from=since,
                timestamp_to=until,
                order_by="timestamp",
                order_desc=True,
            )

            # Query events
            events = await event_store.query(filters)
            all_events.extend(events)

            # Count total for this category
            count_filters = EventFilters(
                event_category=event_category,
                entity_type=entity_type,
                entity_id=entity_id,
                timestamp_from=since,
                timestamp_to=until,
            )
            total_count += await event_store.count(count_filters)

        # Sort combined results by timestamp (newest first)
        all_events.sort(key=lambda e: cast("datetime", e.timestamp), reverse=True)

        # Apply pagination to combined results
        paginated_events = all_events[offset : offset + limit]

        # Convert to response models
        items = [
            HistoryEventResponse(
                id=event.id,
                category=event.event_category,
                timestamp=event.timestamp,
                user_id=event.user_id,
                field_name=event.field_name,
                old_value=event.old_value,
                new_value=event.new_value,
                state_from=event.state_from,
                state_to=event.state_to,
            )
            for event in paginated_events
        ]

        return HistoryListResponse(
            items=items,
            total=total_count,
            limit=limit,
            offset=offset,
        )

    return router
