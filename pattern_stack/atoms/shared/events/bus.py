"""Event system for Pattern Stack framework.

Provides an async-capable event bus for decoupled communication between components.
"""

import asyncio
import inspect
import logging
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, TypeVar, overload
from uuid import uuid4

logger = logging.getLogger(__name__)

T = TypeVar("T")


@dataclass(frozen=True)
class Event(ABC):
    """Base event class for all events in the system.

    All events must inherit from this class and be immutable dataclasses.
    """

    event_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    @abstractmethod
    def event_type(self) -> str:
        """Unique identifier for this event type."""


@dataclass(frozen=True)
class SystemEvent(Event):
    """Generic system event for framework-level notifications."""

    message: str = ""
    level: str = "info"
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def event_type(self) -> str:
        return "system.event"


class EventHandler:
    """Wrapper for event handler functions with metadata."""

    def __init__(
        self,
        handler: Callable[[Event], None | Any],
        priority: int = 0,
        event_types: list[str] | None = None,
    ):
        self.handler = handler
        self.priority = priority
        self.event_types = event_types or []
        self.is_async = asyncio.iscoroutinefunction(handler)

    def can_handle(self, event: Event) -> bool:
        """Check if this handler can handle the given event."""
        return not self.event_types or event.event_type in self.event_types

    async def __call__(self, event: Event) -> Any:
        """Execute the handler."""
        try:
            if self.is_async:
                return await self.handler(event)  # type: ignore[misc]
            return self.handler(event)
        except Exception as e:
            logger.error(f"Error in event handler {self.handler.__name__}: {e}")
            raise


class EventBus:
    """Async-capable event bus for publishing and subscribing to events."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = {}
        self._global_handlers: list[EventHandler] = []
        self._middleware: list[Callable[[Event], Event | None]] = []

    @overload
    def subscribe(
        self,
        event_type: str,
        handler: None = None,
        priority: int = 0,
    ) -> Callable[[Callable[[Event], Any]], Callable[[Event], Any]]:
        """Decorator usage: @bus.subscribe("event.type")"""

    @overload
    def subscribe(
        self,
        event_type: str,
        handler: Callable[[Event], Any],
        priority: int = 0,
    ) -> None:
        """Direct call usage: bus.subscribe("event.type", handler)"""

    def subscribe(
        self,
        event_type: str,
        handler: Callable[[Event], Any] | None = None,
        priority: int = 0,
    ) -> Callable[[Callable[[Event], Any]], Callable[[Event], Any]] | None:
        """Subscribe a handler to a specific event type.

        Can be used as a decorator or called directly:

        Examples:
            As a decorator:
                @bus.subscribe("user.created")
                async def handle_user_created(event: Event) -> None:
                    print(f"User created: {event}")

                @bus.subscribe("user.updated", priority=10)
                def handle_user_updated(event: Event) -> str:
                    return f"Updated: {event.event_id}"

            Direct call:
                bus.subscribe("user.created", handle_user_created)
                bus.subscribe("user.deleted", lambda e: print(e), priority=5)

        Args:
            event_type: The event type to subscribe to
            handler: The handler function (can be sync or async)
            priority: Handler priority (higher = executed first)

        Returns:
            Decorator function when used as @subscribe, or None when called directly
        """

        def _subscribe(
            func: Callable[[Event], None | Any],
        ) -> Callable[[Event], None | Any]:
            if event_type not in self._handlers:
                self._handlers[event_type] = []

            event_handler = EventHandler(func, priority, [event_type])
            self._handlers[event_type].append(event_handler)

            # Sort by priority (descending)
            self._handlers[event_type].sort(key=lambda h: h.priority, reverse=True)
            return func

        # If handler is provided, subscribe it directly
        if handler is not None:
            _subscribe(handler)
            return None

        # Otherwise, return decorator
        return _subscribe

    def subscribe_all(
        self, handler: Callable[[Event], None | Any], priority: int = 0
    ) -> None:
        """Subscribe a handler to all events.

        Args:
            handler: The handler function (can be sync or async)
            priority: Handler priority (higher = executed first)
        """
        event_handler = EventHandler(handler, priority)
        self._global_handlers.append(event_handler)

        # Sort by priority (descending)
        self._global_handlers.sort(key=lambda h: h.priority, reverse=True)

    def unsubscribe(
        self, event_type: str, handler: Callable[[Event], None | Any]
    ) -> None:
        """Unsubscribe a handler from an event type."""
        if event_type in self._handlers:
            self._handlers[event_type] = [
                h for h in self._handlers[event_type] if h.handler != handler
            ]

    def unsubscribe_all(self, handler: Callable[[Event], None | Any]) -> None:
        """Unsubscribe a handler from all events."""
        self._global_handlers = [
            h for h in self._global_handlers if h.handler != handler
        ]

    def add_middleware(self, middleware: Callable[[Event], Event | None]) -> None:
        """Add middleware to process events before handlers.

        Middleware can modify events or stop propagation by returning None.
        """
        self._middleware.append(middleware)

    def remove_middleware(self, middleware: Callable[[Event], Event | None]) -> bool:
        """Remove a specific middleware.

        Args:
            middleware: The middleware function to remove

        Returns:
            True if the middleware was found and removed, False otherwise
        """
        try:
            self._middleware.remove(middleware)
            return True
        except ValueError:
            return False

    def clear_middleware(self) -> None:
        """Clear all middleware without affecting handlers."""
        self._middleware.clear()

    async def publish(self, event: Event) -> list[Any]:
        """Publish an event to all registered handlers.

        Args:
            event: The event to publish

        Returns:
            List of handler results
        """
        # Apply middleware
        processed_event = event
        for middleware in self._middleware:
            if inspect.iscoroutinefunction(middleware):
                result = await middleware(processed_event)
                if result is None:
                    logger.debug(f"Event {event.event_id} stopped by middleware")
                    return []
                processed_event = result
            else:
                result = middleware(processed_event)
                if result is None:
                    logger.debug(f"Event {event.event_id} stopped by middleware")
                    return []
                processed_event = result

        # Get handlers for this event type
        handlers = []

        # Add specific handlers
        if processed_event.event_type in self._handlers:
            handlers.extend(self._handlers[processed_event.event_type])

        # Add global handlers
        handlers.extend(
            [h for h in self._global_handlers if h.can_handle(processed_event)]
        )

        # Sort by priority
        handlers.sort(key=lambda h: h.priority, reverse=True)

        # Execute handlers
        results = []
        for handler in handlers:
            try:
                result = await handler(processed_event)
                results.append(result)
            except Exception as e:
                logger.error(
                    f"Handler {handler.handler.__name__} failed for event "
                    f"{processed_event.event_type}: {e}"
                )
                # Continue executing other handlers

        logger.debug(
            f"Published event {processed_event.event_type} to {len(handlers)} handlers"
        )

        return results

    def clear(self) -> None:
        """Clear all handlers and middleware."""
        self._handlers.clear()
        self._global_handlers.clear()
        self._middleware.clear()

    def get_handler_count(self, event_type: str | None = None) -> int:
        """Get the number of handlers for an event type or total."""
        if event_type:
            return len(self._handlers.get(event_type, []))
        return sum(len(handlers) for handlers in self._handlers.values()) + len(
            self._global_handlers
        )


# Global event bus instance
_global_event_bus: EventBus | None = None


def get_event_bus() -> EventBus:
    """Get the global event bus instance."""
    global _global_event_bus
    if _global_event_bus is None:
        _global_event_bus = EventBus()
    return _global_event_bus


def set_event_bus(event_bus: EventBus) -> None:
    """Set the global event bus instance."""
    global _global_event_bus
    _global_event_bus = event_bus
