"""Global event bus implementation for cross-cutting concerns.

This module provides a publish/subscribe event system for handling
cache invalidation, search indexing, audit logging, and other
cross-cutting concerns.

Example:
    # Initialize the event bus (typically in app startup)
    setup_events()

    # Get the event bus and subscribe to events
    event_bus = get_event_bus()

    def handle_user_created(event: Event) -> None:
        print(f"User created: {event.data['user_id']}")

    event_bus.subscribe("user.created", handle_user_created)

    # Publish events
    await event_bus.publish("user.created", {"user_id": 123})
"""

import asyncio
import logging
from collections.abc import Callable, Coroutine
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, cast

logger = logging.getLogger(__name__)


@dataclass
class Event:
    """Represents an event in the system.

    Attributes:
        type: The event type identifier (e.g., "user.created")
        data: Event-specific data payload
        timestamp: When the event was created (UTC)
    """

    type: str
    data: dict[str, Any]
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))


class EventBus:
    """Global event bus for publish/subscribe messaging.

    Supports both synchronous and asynchronous event handlers.
    Handlers are isolated - errors in one handler won't affect others.

    Example:
        bus = EventBus()

        # Sync handler
        def on_user_created(event: Event) -> None:
            cache.invalidate(f"user:{event.data['user_id']}")

        # Async handler
        async def on_user_created_async(event: Event) -> None:
            await search_index.update_user(event.data['user_id'])

        bus.subscribe("user.created", on_user_created)
        bus.subscribe("user.created", on_user_created_async)

        # Publish event
        await bus.publish("user.created", {"user_id": 123})
    """

    def __init__(self) -> None:
        """Initialize the event bus with empty handler collections."""
        self._handlers: dict[str, list[Callable[[Event], None]]] = {}
        self._async_handlers: dict[
            str, list[Callable[[Event], Coroutine[Any, Any, None]]]
        ] = {}

    def subscribe(
        self,
        event_type: str,
        handler: Callable[[Event], None] | Callable[[Event], Coroutine[Any, Any, None]],
    ) -> None:
        """Subscribe a handler to an event type.

        Handlers can be either synchronous or asynchronous functions.
        The bus automatically detects the handler type.

        Args:
            event_type: The event type to subscribe to (e.g., "user.created")
            handler: Function to call when the event is published

        Example:
            def handle_cache_invalidation(event: Event) -> None:
                cache.invalidate(event.data['cache_key'])

            async def handle_search_update(event: Event) -> None:
                await search.update(event.data)

            bus.subscribe("data.updated", handle_cache_invalidation)
            bus.subscribe("data.updated", handle_search_update)
        """
        if asyncio.iscoroutinefunction(handler):
            if event_type not in self._async_handlers:
                self._async_handlers[event_type] = []
            # Type assertion for async handler
            async_handler = cast(
                "Callable[[Event], Coroutine[Any, Any, None]]", handler
            )
            self._async_handlers[event_type].append(async_handler)
            logger.debug(f"Registered async handler for event type: {event_type}")
        else:
            if event_type not in self._handlers:
                self._handlers[event_type] = []
            # Type assertion for sync handler
            sync_handler = cast("Callable[[Event], None]", handler)
            self._handlers[event_type].append(sync_handler)
            logger.debug(f"Registered sync handler for event type: {event_type}")

    def unsubscribe(
        self,
        event_type: str,
        handler: Callable[[Event], None] | Callable[[Event], Coroutine[Any, Any, None]],
    ) -> None:
        """Unsubscribe a handler from an event type.

        Args:
            event_type: The event type to unsubscribe from
            handler: The handler function to remove
        """
        if asyncio.iscoroutinefunction(handler):
            if event_type in self._async_handlers:
                # Type assertion for async handler
                async_handler = cast(
                    "Callable[[Event], Coroutine[Any, Any, None]]", handler
                )
                if async_handler in self._async_handlers[event_type]:
                    self._async_handlers[event_type].remove(async_handler)
                    logger.debug(
                        f"Unregistered async handler for event type: {event_type}"
                    )
        else:
            if event_type in self._handlers:
                # Type assertion for sync handler
                sync_handler = cast("Callable[[Event], None]", handler)
                if sync_handler in self._handlers[event_type]:
                    self._handlers[event_type].remove(sync_handler)
                    logger.debug(
                        f"Unregistered sync handler for event type: {event_type}"
                    )

    async def publish(self, event_type: str, data: dict[str, Any]) -> None:
        """Publish an event to all subscribed handlers.

        This method is non-blocking and handles errors gracefully.
        If a handler raises an exception, it's logged but doesn't
        affect other handlers.

        Args:
            event_type: The type of event to publish
            data: Event-specific data payload

        Example:
            await bus.publish("user.created", {
                "user_id": 123,
                "email": "user@example.com"
            })
        """
        event = Event(type=event_type, data=data)
        logger.debug(f"Publishing event: {event_type}")

        # Run synchronous handlers
        sync_handlers = self._handlers.get(event_type, [])
        for sync_handler in sync_handlers:
            try:
                sync_handler(event)
            except Exception as e:
                logger.error(
                    f"Sync handler error for {event_type}: {e}",
                    exc_info=True,
                    extra={"event_type": event_type, "handler": sync_handler.__name__},
                )

        # Run asynchronous handlers
        async_handlers = self._async_handlers.get(event_type, [])
        for async_handler in async_handlers:
            try:
                await async_handler(event)
            except Exception as e:
                logger.error(
                    f"Async handler error for {event_type}: {e}",
                    exc_info=True,
                    extra={"event_type": event_type, "handler": async_handler.__name__},
                )

    def get_handler_count(self, event_type: str) -> int:
        """Get the total number of handlers for an event type.

        Args:
            event_type: The event type to check

        Returns:
            Total number of handlers (sync + async) for the event type
        """
        sync_count = len(self._handlers.get(event_type, []))
        async_count = len(self._async_handlers.get(event_type, []))
        return sync_count + async_count

    def get_event_types(self) -> set[str]:
        """Get all event types that have registered handlers.

        Returns:
            Set of event type strings
        """
        return set(self._handlers.keys()) | set(self._async_handlers.keys())


# Global event bus instance
_event_bus: EventBus | None = None


def setup_events() -> None:
    """Initialize the global event bus.

    This should be called once during application startup,
    typically in the main application factory or startup script.

    Example:
        # In your app startup
        setup_events()

        # Now you can use get_event_bus() anywhere
        bus = get_event_bus()
    """
    global _event_bus
    _event_bus = EventBus()
    logger.info("Event bus initialized")


def get_event_bus() -> EventBus:
    """Get the global event bus instance.

    Returns:
        The global EventBus instance

    Raises:
        RuntimeError: If the event bus hasn't been initialized with setup_events()

    Example:
        bus = get_event_bus()
        await bus.publish("data.updated", {"table": "users"})
    """
    if _event_bus is None:
        raise RuntimeError("Event bus not initialized. Call setup_events() first.")
    return _event_bus


def reset_events() -> None:
    """Reset the global event bus (primarily for testing).

    This clears all handlers and resets the global state.
    Should only be used in test cleanup.
    """
    global _event_bus
    _event_bus = None
    logger.debug("Event bus reset")


# Standard event type patterns for consistency across the application
class EventTypes:
    """Standard event type constants.

    Use these constants for consistent event naming across the application.
    Following the pattern: {entity}.{action} or {operation}.{status}

    Example:
        await bus.publish(EventTypes.USER_CREATED, {"user_id": 123})
        await bus.publish(EventTypes.SYNC_COMPLETED, {"table": "players"})
    """

    # User events
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DELETED = "user.deleted"
    USER_STATUS_CHANGED = "user.status_changed"

    # Player events
    PLAYER_CREATED = "player.created"
    PLAYER_UPDATED = "player.updated"
    PLAYER_DELETED = "player.deleted"
    PLAYER_STATUS_CHANGED = "player.status_changed"

    # Team events
    TEAM_CREATED = "team.created"
    TEAM_UPDATED = "team.updated"
    TEAM_DELETED = "team.deleted"

    # Game events
    GAME_CREATED = "game.created"
    GAME_UPDATED = "game.updated"
    GAME_COMPLETED = "game.completed"

    # Data sync events
    SYNC_STARTED = "sync.started"
    SYNC_COMPLETED = "sync.completed"
    SYNC_FAILED = "sync.failed"

    # Cache events
    CACHE_INVALIDATED = "cache.invalidated"
    CACHE_REFRESHED = "cache.refreshed"
