"""Context management for pattern operations.

This module provides context management for tracking who is performing
operations on patterns, useful for audit trails and change tracking.
"""

from contextvars import ContextVar
from types import TracebackType
from typing import Any
from uuid import UUID

# Context variable for storing current user ID
_current_user_id: ContextVar[UUID | None] = ContextVar("current_user_id", default=None)

# Context variable for storing request metadata
_request_context: ContextVar[dict[str, Any] | None] = ContextVar("request_context", default=None)


def set_current_user_id(user_id: UUID | None) -> None:
    """Set the current user ID in context.

    This should be called at the beginning of a request or operation
    to track who is performing actions.

    Args:
        user_id: UUID of the current user, or None for anonymous
    """
    _current_user_id.set(user_id)


def get_current_user_id() -> UUID | None:
    """Get the current user ID from context.

    Returns:
        UUID of the current user, or None if not set
    """
    return _current_user_id.get()


def clear_current_user_id() -> None:
    """Clear the current user ID from context."""
    _current_user_id.set(None)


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
        self,
        user_id: UUID | None = None,
        request_context: dict[str, Any] | None = None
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
        exc_tb: TracebackType | None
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
