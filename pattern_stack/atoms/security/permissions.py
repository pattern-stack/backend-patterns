"""Role-based access control (RBAC) decorators and utilities."""

# PERFORMANCE FIX: Moved asyncio import to module level (was importing inline)
import asyncio
from collections.abc import Callable
from functools import wraps
from typing import Any, Protocol, TypeVar

from fastapi import HTTPException, status

F = TypeVar("F", bound=Callable[..., Any])


class User(Protocol):
    """Protocol for user objects with permissions and roles."""

    permissions: list[str]
    roles: list[str]
    is_superuser: bool = False


def require_permission(*permissions: str) -> Callable[[F], F]:
    """
    Decorator to require specific permissions for a route.

    Args:
        permissions: Required permissions (any of these)

    Returns:
        Decorated function that checks permissions

    Performance:
        Target: <1ms per operation

    Example:
        @require_permission("users:read", "admin:all")
        async def get_users():
            pass
    """

    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            # Get current user from kwargs (injected by dependency)
            current_user = kwargs.get("current_user")

            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required",
                )

            # Check if user has any of the required permissions
            user_permissions = getattr(current_user, "permissions", [])

            # Admin bypass - if user has admin:all permission
            if "admin:all" in user_permissions:
                return await func(*args, **kwargs)

            # Check if user has any of the required permissions
            if not any(perm in user_permissions for perm in permissions):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission denied. Required: {', '.join(permissions)}",
                )

            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            # Get current user from kwargs (injected by dependency)
            current_user = kwargs.get("current_user")

            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required",
                )

            # Check if user has any of the required permissions
            user_permissions = getattr(current_user, "permissions", [])

            # Admin bypass
            if "admin:all" in user_permissions:
                return func(*args, **kwargs)

            # Check permissions
            if not any(perm in user_permissions for perm in permissions):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission denied. Required: {', '.join(permissions)}",
                )

            return func(*args, **kwargs)

        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore

    return decorator


def require_role(*roles: str) -> Callable[[F], F]:
    """
    Decorator to require specific roles for a route.

    Args:
        roles: Required roles (any of these)

    Returns:
        Decorated function that checks roles

    Example:
        @require_role("admin", "moderator")
        async def moderate_content():
            pass
    """

    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            # Get current user from kwargs
            current_user = kwargs.get("current_user")

            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required",
                )

            # Check if user has any of the required roles
            user_roles = getattr(current_user, "roles", [])

            # Superuser bypass
            if "superuser" in user_roles or getattr(
                current_user, "is_superuser", False
            ):
                return await func(*args, **kwargs)

            # Check roles
            if not any(role in user_roles for role in roles):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Role required. Need one of: {', '.join(roles)}",
                )

            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            # Get current user from kwargs
            current_user = kwargs.get("current_user")

            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required",
                )

            # Check if user has any of the required roles
            user_roles = getattr(current_user, "roles", [])

            # Superuser bypass
            if "superuser" in user_roles or getattr(
                current_user, "is_superuser", False
            ):
                return func(*args, **kwargs)

            # Check roles
            if not any(role in user_roles for role in roles):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Role required. Need one of: {', '.join(roles)}",
                )

            return func(*args, **kwargs)

        # Return appropriate wrapper
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore

    return decorator


def check_permissions(
    user: User | Any,
    required_permissions: list[str] | None = None,
    required_roles: list[str] | None = None,
    require_all: bool = False,
) -> bool:
    """
    Check if a user has required permissions and/or roles.

    Args:
        user: User object with permissions and roles attributes
        required_permissions: List of required permissions
        required_roles: List of required roles
        require_all: If True, require all permissions/roles. If False, require any.

    Returns:
        True if user has required permissions/roles, False otherwise
    """
    if not user:
        return False

    # Superuser bypass
    if getattr(user, "is_superuser", False):
        return True

    # Check permissions
    if required_permissions:
        user_permissions = getattr(user, "permissions", [])

        # Admin bypass for permissions
        if "admin:all" in user_permissions:
            return True

        if require_all:
            # User must have all permissions
            if not all(perm in user_permissions for perm in required_permissions):
                return False
        else:
            # User must have at least one permission
            if not any(perm in user_permissions for perm in required_permissions):
                return False

    # Check roles
    if required_roles:
        user_roles = getattr(user, "roles", [])

        # Superuser role bypass
        if "superuser" in user_roles:
            return True

        if require_all:
            # User must have all roles
            if not all(role in user_roles for role in required_roles):
                return False
        else:
            # User must have at least one role
            if not any(role in user_roles for role in required_roles):
                return False

    return True


# Role hierarchy definitions
ROLE_HIERARCHY = {
    "superuser": ["admin", "moderator", "editor", "viewer"],
    "admin": ["moderator", "editor", "viewer"],
    "moderator": ["editor", "viewer"],
    "editor": ["viewer"],
    "viewer": [],
}


def has_role_or_higher(user: User | Any, required_role: str) -> bool:
    """
    Check if user has a role or a higher role in the hierarchy.

    Args:
        user: User object with roles attribute
        required_role: Required role to check

    Returns:
        True if user has the role or a higher role
    """
    if not user:
        return False

    user_roles = getattr(user, "roles", [])

    # Direct role check
    if required_role in user_roles:
        return True

    # Check if user has a higher role
    for user_role in user_roles:
        if user_role in ROLE_HIERARCHY and required_role in ROLE_HIERARCHY[user_role]:
            return True

    return False


# Common permission groups
PERMISSION_GROUPS = {
    "users:all": ["users:create", "users:read", "users:update", "users:delete"],
    "content:all": [
        "content:create",
        "content:read",
        "content:update",
        "content:delete",
        "content:publish",
    ],
    "admin:all": ["*"],  # Wildcard for all permissions
}


def expand_permission_groups(permissions: list[str]) -> set[str]:
    """
    Expand permission groups into individual permissions.

    Args:
        permissions: List of permissions that may include groups

    Returns:
        Set of expanded individual permissions
    """
    expanded = set()

    for perm in permissions:
        if perm in PERMISSION_GROUPS:
            # Add all permissions in the group
            for group_perm in PERMISSION_GROUPS[perm]:
                if group_perm == "*":
                    # Wildcard means all permissions
                    return {"*"}
                expanded.add(group_perm)
        else:
            expanded.add(perm)

    return expanded
