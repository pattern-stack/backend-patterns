"""Scope management for multi-tenant and relationship-based context.

This module provides a registry for application-defined scope loaders that
populate request context with user-specific data (e.g., household_ids, org_ids).

Scopes are loaded automatically during session initialization after authentication,
making them available to all layers without explicit passing.

Example:
    # In your app's main.py or scopes.py
    from pattern_stack.atoms.patterns.scope import ScopeRegistry

    @ScopeRegistry.register("household_ids")
    async def load_households(db: AsyncSession, user_id: UUID) -> list[UUID]:
        memberships = await MembershipService().list_for_user(db, user_id)
        return [m.household_id for m in memberships]

    # Then in any service/API layer:
    from pattern_stack.atoms.patterns.scope import get_scope

    household_ids = get_scope("household_ids")  # Returns list[UUID]
"""

import threading
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from typing import TYPE_CHECKING, Any, ClassVar, TypeVar, overload
from uuid import UUID

from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)

# Type for scope loader functions
T = TypeVar("T")
ScopeLoader = Callable[["AsyncSession", UUID], Awaitable[Any]]

# Context variable for storing loaded scopes (None default, set on first use)
_scopes: ContextVar[dict[str, Any] | None] = ContextVar("scopes", default=None)


class ScopeRegistry:
    """Registry for application-defined scope loaders.

    Apps register scope loaders at startup using the @register decorator.
    Loaders are called during session initialization to populate context.

    Example:
        @ScopeRegistry.register("org_ids")
        async def load_orgs(db: AsyncSession, user_id: UUID) -> list[UUID]:
            return await OrgMembershipService().get_org_ids(db, user_id)
    """

    _loaders: ClassVar[dict[str, ScopeLoader]] = {}
    _lock: ClassVar[threading.Lock] = threading.Lock()
    _failed_scopes: ClassVar[set[str]] = set()  # Track scopes that failed to load

    @classmethod
    def register(cls, name: str) -> Callable[[ScopeLoader], ScopeLoader]:
        """Decorator to register a scope loader.

        Args:
            name: The scope name (e.g., "household_ids", "org_ids")

        Returns:
            Decorator function

        Example:
            @ScopeRegistry.register("team_ids")
            async def load_teams(db, user_id):
                return await TeamService().get_ids_for_user(db, user_id)
        """

        def decorator(fn: ScopeLoader) -> ScopeLoader:
            with cls._lock:
                if name in cls._loaders:
                    logger.warning(
                        f"Scope '{name}' is being re-registered, overwriting previous loader"
                    )
                cls._loaders[name] = fn
                logger.debug(f"Registered scope loader: {name}")
            return fn

        return decorator

    @classmethod
    async def load_all(
        cls, db: "AsyncSession", user_id: UUID, *, strict: bool = False
    ) -> dict[str, Any]:
        """Load all registered scopes for a user.

        Called during session initialization after authentication.

        Args:
            db: Database session
            user_id: Authenticated user's ID
            strict: If True, raise exception on any loader failure. Default False.

        Returns:
            Dictionary of scope_name -> loaded_value

        Raises:
            RuntimeError: If strict=True and any scope fails to load
        """
        scopes: dict[str, Any] = {}
        cls._failed_scopes.clear()  # Reset for this load cycle

        for name, loader in cls._loaders.items():
            try:
                scopes[name] = await loader(db, user_id)
                logger.debug(f"Loaded scope '{name}': {scopes[name]}")
            except Exception as e:
                cls._failed_scopes.add(name)
                logger.error(f"Failed to load scope '{name}' for user {user_id}: {e}")
                if strict:
                    raise RuntimeError(f"Scope '{name}' failed to load: {e}") from e
                scopes[name] = None  # Don't fail auth, but scope is unavailable

        return scopes

    @classmethod
    def get_registered_scopes(cls) -> list[str]:
        """Get list of registered scope names.

        Useful for debugging and introspection.

        Returns:
            List of registered scope names
        """
        return list(cls._loaders.keys())

    @classmethod
    def get_failed_scopes(cls) -> set[str]:
        """Get names of scopes that failed to load in the last load_all() call.

        Useful for debugging and monitoring.

        Returns:
            Set of scope names that failed to load
        """
        return cls._failed_scopes.copy()

    @classmethod
    def clear(cls) -> None:
        """Clear all registered loaders. Primarily for testing."""
        with cls._lock:
            cls._loaders.clear()
            cls._failed_scopes.clear()


def set_scopes(scopes: dict[str, Any]) -> None:
    """Set loaded scopes in context.

    Called by initialize_session() after loading all scopes.

    Args:
        scopes: Dictionary of scope_name -> value
    """
    _scopes.set(scopes)


@overload
def get_scope(name: str) -> Any | None: ...


@overload
def get_scope(name: str, default: T) -> T | Any: ...


def get_scope(name: str, default: T | None = None) -> T | Any | None:
    """Get a specific scope value from context.

    Args:
        name: Scope name (e.g., "household_ids")
        default: Default value if scope not found. When provided, the return
            type includes the default's type for better type inference.

    Returns:
        The scope value, or default if not found

    Example:
        # Without default - may return None
        household_ids = get_scope("household_ids")
        if household_ids is None:
            raise PermissionError("No household context")

        # With default - returns list type
        household_ids = get_scope("household_ids", [])
        for hid in household_ids:  # Type checker knows this is iterable
            ...
    """
    scopes = _scopes.get()
    if scopes is None:
        return default
    return scopes.get(name, default)


def get_all_scopes() -> dict[str, Any]:
    """Get all loaded scopes from context.

    Returns:
        Dictionary of all scope_name -> value pairs
    """
    scopes = _scopes.get()
    return scopes.copy() if scopes else {}


def clear_scopes() -> None:
    """Clear scopes from context. Called at end of request."""
    _scopes.set(None)


async def initialize_session(
    db: "AsyncSession",
    user: Any = None,
    user_id: UUID | None = None,
    *,
    strict: bool = False,
) -> None:
    """Initialize session context after authentication.

    This is THE entry point for setting up request context. Call this after
    authentication in any organism (REST, CLI, Worker, etc.).

    Sets:
    - Current user ID in context (for audit trails, change tracking)
    - All registered scopes (loaded from database)

    Args:
        db: Database session
        user: Any object with an 'id' attribute (e.g., User model). Can be None
            if using user_id directly.
        user_id: User ID (alternative to passing user object)
        strict: If True, raise exception on any scope loader failure

    Example:
        # In REST dependency
        user = await validate_token(db, token)
        await initialize_session(db, user)

        # In CLI command
        user = await get_user_from_config()
        await initialize_session(db, user)

        # Using user_id directly
        await initialize_session(db, user_id=current_user_id)
    """
    from pattern_stack.atoms.patterns.context import set_current_user_id

    # Get user_id from user object or direct parameter
    uid = user_id if user_id is not None else getattr(user, "id", None)

    if uid is None:
        logger.warning("initialize_session called without valid user/user_id")
        return

    # Set user context (for audit trails, change tracking)
    set_current_user_id(uid)

    # Load all registered scopes
    scopes = await ScopeRegistry.load_all(db, uid, strict=strict)
    set_scopes(scopes)

    logger.debug(
        f"Session initialized for user {uid} with scopes: {list(scopes.keys())}"
    )


def cleanup_session() -> None:
    """Clean up session context at end of request.

    Clears user context and scopes. Call this in middleware/cleanup handlers.
    """
    from pattern_stack.atoms.patterns.context import clear_current_user_id

    clear_current_user_id()
    clear_scopes()
