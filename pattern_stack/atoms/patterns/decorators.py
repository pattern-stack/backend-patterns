"""Activity tracking decorators for Pattern Stack framework.

This module provides automatic activity tracking capabilities for ActorPattern
entities through decorators and event-driven mechanisms.
"""

import asyncio
import functools
import inspect
from collections.abc import Callable
from typing import Any, TypeVar, cast

from pattern_stack.atoms.events import EventCategory, EventData, get_event_store
from pattern_stack.atoms.patterns.context import get_current_user_id
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)

F = TypeVar("F", bound=Callable[..., Any])


class ActivityTrackingError(Exception):
    """Base exception for activity tracking errors."""


def tracks_activity(
    func: F | None = None,
    *,
    actor_param: str | None = None,
    actor_attr: str | None = None,
    activity_type: str | None = None,
    include_metadata: bool = True,
) -> F | Callable[[F], F]:
    """Decorator that automatically tracks activity for ActorPattern entities.

    This decorator automatically calls record_activity() on the actor entity
    after the decorated method executes successfully.

    Args:
        func: The function to decorate (when used without parentheses)
        actor_param: Name of parameter containing the actor entity
        actor_attr: Attribute path to actor if nested (e.g., "household.actor")
        activity_type: Custom activity type for event metadata
        include_metadata: Whether to include method arguments in activity metadata

    Returns:
        Decorated function that tracks activity

    Examples:
        >>> # Simple usage - assumes 'self' is the actor
        >>> @tracks_activity
        >>> async def update_profile(self, data):
        ...     pass

        >>> # Specify which parameter contains the actor
        >>> @tracks_activity(actor_param='household')
        >>> async def add_member(self, household, user):
        ...     pass

        >>> # Access nested actor
        >>> @tracks_activity(actor_attr='entity.actor')
        >>> async def process_entity(self, entity):
        ...     pass
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            # Execute the original function
            result = func(*args, **kwargs)

            # Track activity after successful execution
            try:
                _track_activity_for_call(
                    func,
                    args,
                    kwargs,
                    actor_param,
                    actor_attr,
                    activity_type,
                    include_metadata,
                )
            except Exception as e:
                logger.warning(f"Failed to track activity for {func.__name__}: {e}")

            return result

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            # Execute the original function
            result = await func(*args, **kwargs)

            # Track activity after successful execution
            try:
                _track_activity_for_call(
                    func,
                    args,
                    kwargs,
                    actor_param,
                    actor_attr,
                    activity_type,
                    include_metadata,
                )
            except Exception as e:
                logger.warning(f"Failed to track activity for {func.__name__}: {e}")

            return result

        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return cast("F", async_wrapper)
        return cast("F", sync_wrapper)

    # Handle decoration with and without parentheses
    if func is None:
        # Called with parentheses: @tracks_activity(...)
        return decorator
    # Called without parentheses: @tracks_activity
    return decorator(func)


def _track_activity_for_call(
    func: Callable[..., Any],
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    actor_param: str | None,
    actor_attr: str | None,
    activity_type: str | None,
    include_metadata: bool,
) -> None:
    """Internal helper to track activity for a function call.

    Args:
        func: The function that was called
        args: Positional arguments passed to the function
        kwargs: Keyword arguments passed to the function
        actor_param: Name of parameter containing the actor
        actor_attr: Attribute path to actor if nested
        activity_type: Custom activity type for metadata
        include_metadata: Whether to include call metadata
    """
    # Find the actor entity
    actor = _find_actor_entity(func, args, kwargs, actor_param, actor_attr)

    if actor is None:
        logger.debug(f"No actor found for {func.__name__}, skipping activity tracking")
        return

    # Check if the entity has record_activity method
    if not hasattr(actor, "record_activity"):
        logger.debug(
            f"Entity {type(actor).__name__} doesn't have record_activity method"
        )
        return

    # Record the activity
    try:
        actor.record_activity()
        logger.debug(
            f"Recorded activity for {type(actor).__name__} via {func.__name__}"
        )

        # Emit activity event if the actor supports it
        if include_metadata and hasattr(actor, "id"):
            _emit_activity_event(
                actor,
                func.__name__,
                activity_type or f"{func.__name__}_activity",
                args,
                kwargs,
            )

    except Exception as e:
        logger.warning(f"Failed to record activity on actor: {e}")


def _find_actor_entity(
    func: Callable[..., Any],
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    actor_param: str | None,
    actor_attr: str | None,
) -> Any | None:
    """Find the actor entity from function arguments.

    Args:
        func: The function being called
        args: Positional arguments
        kwargs: Keyword arguments
        actor_param: Specific parameter name to look for
        actor_attr: Attribute path for nested actors

    Returns:
        The actor entity or None if not found
    """
    # Get function signature
    sig = inspect.signature(func)
    bound_args = sig.bind(*args, **kwargs)
    bound_args.apply_defaults()

    # If actor_param is specified, look for that parameter
    if actor_param:
        actor = bound_args.arguments.get(actor_param)
    else:
        # Default: assume 'self' is the actor (for methods)
        actor = bound_args.arguments.get("self")

        # Fallback: look for common actor parameter names
        if actor is None:
            for param_name in ["actor", "entity", "instance", "obj"]:
                actor = bound_args.arguments.get(param_name)
                if actor is not None:
                    break

    # Handle nested actor access
    if actor is not None and actor_attr:
        for attr in actor_attr.split("."):
            actor = getattr(actor, attr, None)
            if actor is None:
                break

    return actor


def _emit_activity_event(
    actor: Any,
    method_name: str,
    activity_type: str,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> None:
    """Emit an activity event for tracking purposes.

    Args:
        actor: The actor entity
        method_name: Name of the method that triggered activity
        activity_type: Type of activity
        args: Method arguments
        kwargs: Method keyword arguments
    """
    try:
        # Prepare metadata
        metadata = {
            "method": method_name,
            "activity_type": activity_type,
            "actor_type": getattr(actor, "actor_type", None),
            "display_name": getattr(actor, "display_name", None),
        }

        # Add current user if available
        user_id = get_current_user_id()

        # Create activity event
        event_data = EventData(
            event_category=EventCategory.ACTIVITY,
            event_type=f"{type(actor).__name__.lower()}.activity",
            entity_type=type(actor).__name__,
            entity_id=actor.id,
            user_id=user_id,
            metadata=metadata,
        )

        # Emit event asynchronously (non-blocking)
        event_store = get_event_store()
        if event_store:
            # Use the existing async emission mechanism from BasePattern
            from pattern_stack.atoms.patterns.base import BasePattern

            if isinstance(actor, BasePattern):
                BasePattern._emit_event_sync(event_store, event_data)
            else:
                # Fallback: try to emit directly
                logger.debug(
                    f"Direct event emission for non-Pattern entity: {event_data}"
                )

    except Exception as e:
        logger.debug(f"Failed to emit activity event: {e}")


def activity_trigger(event_type: str) -> Callable[[F], F]:
    """Decorator to mark a method as an activity trigger.

    This decorator is used in conjunction with Pattern.activity_triggers
    configuration to automatically track activity when specific methods
    are called.

    Args:
        event_type: The event type that triggers activity tracking

    Returns:
        Decorated function

    Example:
        >>> class Household(ActorPattern):
        ...     class Pattern:
        ...         activity_triggers = ["member_added"]
        ...
        ...     @activity_trigger("member_added")
        ...     def add_member(self, user):
        ...         # Activity automatically tracked
        ...         pass
    """

    def decorator(func: F) -> F:
        # Store the event type as a function attribute
        func._activity_trigger_event = event_type  # type: ignore[attr-defined]

        @functools.wraps(func)
        def sync_wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
            result = func(self, *args, **kwargs)

            # Check if this event type is in the pattern's activity_triggers
            if (
                hasattr(self, "Pattern")
                and hasattr(self.Pattern, "activity_triggers")
                and event_type in self.Pattern.activity_triggers
                and hasattr(self, "record_activity")
            ):
                try:
                    self.record_activity()
                    logger.debug(
                        f"Activity tracked for {event_type} on {type(self).__name__}"
                    )
                except Exception as e:
                    logger.warning(f"Failed to track activity for {event_type}: {e}")

            return result

        @functools.wraps(func)
        async def async_wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
            result = await func(self, *args, **kwargs)

            # Check if this event type is in the pattern's activity_triggers
            if (
                hasattr(self, "Pattern")
                and hasattr(self.Pattern, "activity_triggers")
                and event_type in self.Pattern.activity_triggers
                and hasattr(self, "record_activity")
            ):
                try:
                    self.record_activity()
                    logger.debug(
                        f"Activity tracked for {event_type} on {type(self).__name__}"
                    )
                except Exception as e:
                    logger.warning(f"Failed to track activity for {event_type}: {e}")

            return result

        if asyncio.iscoroutinefunction(func):
            return cast("F", async_wrapper)
        return cast("F", sync_wrapper)

    return decorator
