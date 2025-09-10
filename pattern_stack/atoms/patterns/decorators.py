"""Activity tracking decorators for Pattern Stack framework.

This module provides automatic activity tracking capabilities for ActorPattern
entities through decorators and event-driven mechanisms.
"""

import asyncio
import functools
import inspect
import weakref
from collections.abc import Callable
from functools import lru_cache
from typing import Any, ParamSpec, TypeVar, cast

from pattern_stack.atoms.config import settings
from pattern_stack.atoms.patterns.context import get_current_user_id
from pattern_stack.atoms.shared.events import EventCategory, EventData, get_event_store
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)

F = TypeVar("F", bound=Callable[..., Any])
P = ParamSpec("P")


# TODO: Replace with cache atom when implemented
# See: https://linear.app/dugsapps/issue/BE-72
@lru_cache(maxsize=settings.SIGNATURE_CACHE_SIZE)
def _get_cached_signature(func: Callable[..., Any]) -> inspect.Signature:
    """Cache function signatures to avoid repeated introspection.

    This significantly improves performance for frequently called decorated methods.

    Args:
        func: The function to get the signature for

    Returns:
        The cached signature of the function
    """
    return inspect.signature(func)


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

    Optimized with fast path for common cases to avoid expensive signature introspection.

    Args:
        func: The function being called
        args: Positional arguments
        kwargs: Keyword arguments
        actor_param: Specific parameter name to look for
        actor_attr: Attribute path for nested actors

    Returns:
        The actor entity or None if not found
    """
    # Fast path: Most common case - method calls with 'self' as first argument
    if actor_param is None and actor_attr is None and args:
        # Check if first argument looks like an actor (has record_activity)
        potential_actor = args[0]
        if hasattr(potential_actor, "record_activity"):
            return potential_actor

    # Fast path: Direct parameter lookup in kwargs
    if actor_param and actor_param in kwargs:
        actor = kwargs[actor_param]
        if actor_attr:
            # Handle nested actor access
            for attr in actor_attr.split("."):
                actor = getattr(actor, attr, None)
                if actor is None:
                    break
        return actor

    # Slower path: Need signature introspection
    # Use cached signature for performance
    sig = _get_cached_signature(func)

    try:
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()
    except TypeError:
        # Binding failed, likely due to incorrect arguments
        logger.debug(f"Failed to bind arguments for {func.__name__}")
        return None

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


# Monitoring hooks for activity event emissions
_activity_event_failures: int = 0
_activity_event_successes: int = 0
_activity_monitoring_hooks: list[Callable[[bool, str], None]] = []


def add_activity_monitoring_hook(hook: Callable[[bool, str], None]) -> None:
    """Add a monitoring hook for activity event emissions.

    Args:
        hook: Function called with (success: bool, details: str) after each emission attempt
    """
    _activity_monitoring_hooks.append(hook)


def get_activity_metrics() -> dict[str, int]:
    """Get current activity event metrics.

    Returns:
        Dictionary with 'failures' and 'successes' counts
    """
    return {
        "failures": _activity_event_failures,
        "successes": _activity_event_successes,
    }


def _emit_activity_event(
    actor: Any,
    method_name: str,
    activity_type: str,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    retry_count: int = 0,
    max_retries: int = 3,
) -> None:
    """Emit an activity event for tracking purposes with retry logic.

    Args:
        actor: The actor entity
        method_name: Name of the method that triggered activity
        activity_type: Type of activity
        args: Method arguments
        kwargs: Method keyword arguments
        retry_count: Current retry attempt number
        max_retries: Maximum number of retry attempts
    """
    global _activity_event_failures, _activity_event_successes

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

        # Check if we're in an async context
        try:
            asyncio.get_running_loop()
            is_async_context = True
        except RuntimeError:
            is_async_context = False

        # Emit event asynchronously (non-blocking)
        event_store = get_event_store()
        if event_store:
            # Use the existing async emission mechanism from BasePattern
            from pattern_stack.atoms.patterns.base import BasePattern

            if isinstance(actor, BasePattern):
                # Use appropriate emission method based on context
                if is_async_context:
                    # We're in async context, create a task
                    task = asyncio.create_task(event_store.emit(event_data))
                    # Store weak reference to prevent garbage collection
                    BasePattern._event_tasks.add(weakref.ref(task))
                else:
                    # Use sync emission helper
                    BasePattern._emit_event_sync(event_store, event_data)

                # Record success
                _activity_event_successes += 1

                # Call monitoring hooks
                for hook in _activity_monitoring_hooks:
                    try:
                        hook(
                            True,
                            f"Activity event emitted for {type(actor).__name__}.{method_name}",
                        )
                    except Exception as hook_error:
                        logger.debug(f"Monitoring hook error: {hook_error}")
            else:
                # Fallback: try to emit directly
                logger.debug(
                    f"Direct event emission for non-Pattern entity: {event_data}"
                )

    except Exception as e:
        _activity_event_failures += 1
        error_msg = f"Failed to emit activity event (attempt {retry_count + 1}/{max_retries}): {e}"
        logger.warning(error_msg)

        # Call monitoring hooks
        for hook in _activity_monitoring_hooks:
            try:
                hook(False, error_msg)
            except Exception as hook_error:
                logger.debug(f"Monitoring hook error: {hook_error}")

        # Retry with exponential backoff
        if retry_count < max_retries - 1:
            import time

            delay = (2**retry_count) * 0.1  # 0.1s, 0.2s, 0.4s
            time.sleep(delay)
            _emit_activity_event(
                actor,
                method_name,
                activity_type,
                args,
                kwargs,
                retry_count + 1,
                max_retries,
            )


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
