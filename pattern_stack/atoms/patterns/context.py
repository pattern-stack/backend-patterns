"""Context management for pattern operations.

This module provides context management for tracking who is performing
operations on patterns, useful for audit trails and change tracking.
"""

from contextvars import ContextVar
from types import TracebackType
from typing import Any
from uuid import UUID

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)

# Context variable for storing current user ID
_current_user_id: ContextVar[UUID | None] = ContextVar("current_user_id", default=None)

# Context variable for storing request metadata
_request_context: ContextVar[dict[str, Any] | None] = ContextVar(
    "request_context", default=None
)


def set_current_user_id(user_id: UUID | None) -> None:
    """Set the current user ID in context.

    This should be called at the beginning of a request or operation
    to track who is performing actions.

    Args:
        user_id: UUID of the current user, or None for anonymous

    Raises:
        ValueError: If user_id is not a valid UUID format
    """
    # Validate UUID format if provided
    if user_id is not None and not isinstance(user_id, UUID):
        try:  # type: ignore[unreachable]
            # Try to create UUID from string to validate format
            user_id = UUID(str(user_id))
        except (ValueError, TypeError) as e:
            logger.error(f"Invalid user ID format provided: {user_id}")
            raise ValueError(
                f"user_id must be a valid UUID or None, got {type(user_id).__name__}: {user_id}"
            ) from e

    # Get previous user for audit logging
    previous_user = _current_user_id.get()

    # Set the new user ID
    _current_user_id.set(user_id)

    # Audit log the context change (using configurable log level)
    if user_id != previous_user:
        settings = get_settings()
        log_level_str = settings.PATTERN_CONTEXT_LOG_LEVEL.upper()

        # Choose the appropriate logging method based on configured level
        if log_level_str == "DEBUG":
            log_func = logger.debug
        elif log_level_str == "INFO":
            log_func = logger.info
        elif log_level_str == "WARNING":
            log_func = logger.warning
        elif log_level_str == "ERROR":
            log_func = logger.error
        else:
            log_func = logger.debug  # Default to debug for invalid levels

        if user_id is None:
            log_func(f"User context cleared (was: {previous_user})")
        elif previous_user is None:
            log_func(f"User context set: {user_id}")
        else:
            log_func(f"User context changed: {previous_user} -> {user_id}")


def get_current_user_id() -> UUID | None:
    """Get the current user ID from context.

    Returns:
        UUID of the current user, or None if not set
    """
    return _current_user_id.get()


def clear_current_user_id() -> None:
    """Clear the current user ID from context."""
    set_current_user_id(None)


def set_request_context(context: dict[str, Any] | None) -> None:
    """Set additional request context.

    This can include metadata like IP address, user agent, etc.

    Args:
        context: Dictionary of request metadata
    """
    _request_context.set(context)


def get_request_context() -> dict[str, Any] | None:
    """Get the current request context.

    Returns:
        Dictionary of request metadata, or None if not set
    """
    return _request_context.get()


def clear_request_context() -> None:
    """Clear the request context."""
    _request_context.set(None)


class ContextManager:
    """Context manager for setting user and request context.

    Example:
        >>> with ContextManager(user_id=user.id):
        ...     # Operations here will be tracked with this user
        ...     product.price = 29.99
        ...     await db.commit()
    """

    def __init__(
        self, user_id: UUID | None = None, request_context: dict[str, Any] | None = None
    ):
        """Initialize context manager.

        Args:
            user_id: User ID to set in context
            request_context: Additional request metadata
        """
        self.user_id = user_id
        self.request_context = request_context
        self._previous_user_id: UUID | None = None
        self._previous_context: dict[str, Any] | None = None

    def __enter__(self) -> "ContextManager":
        """Enter context, saving previous values."""
        self._previous_user_id = get_current_user_id()
        self._previous_context = get_request_context()

        if self.user_id is not None:
            set_current_user_id(self.user_id)
        if self.request_context is not None:
            set_request_context(self.request_context)

        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit context, restoring previous values."""
        set_current_user_id(self._previous_user_id)
        set_request_context(self._previous_context)


# For backward compatibility and testing
def mock_user_context(user_id: UUID | None = None) -> ContextManager:
    """Create a mock user context for testing.

    Args:
        user_id: User ID to use in context

    Returns:
        ContextManager instance
    """
    return ContextManager(user_id=user_id)
