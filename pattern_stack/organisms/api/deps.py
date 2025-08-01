"""Shared API dependencies for the organisms layer.

This module provides common dependencies used across all API endpoints,
including database sessions and authentication/authorization checks.

The dependencies follow FastAPI's dependency injection pattern and are
designed to be easily migrated from mock to real authentication when ready.

Example usage:
    from fastapi import APIRouter, Depends
    from sqlalchemy.ext.asyncio import AsyncSession

    from pattern_stack.organisms.api.deps import get_db, get_current_active_user

    router = APIRouter()

    @router.get("/protected")
    async def protected_endpoint(
        current_user: MockUser = Depends(get_current_active_user),
        db: AsyncSession = Depends(get_db)
    ):
        return {"user": current_user.email}
"""


from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.data.session import get_db as get_async_session
from pattern_stack.molecules.auth.dependencies import (
    MockUser,
    UserRole,
)
from pattern_stack.molecules.auth.dependencies import (
    get_current_user as get_mock_user,
)

# Re-export database session dependency for convenience
get_db = get_async_session


async def get_current_user(
    db: AsyncSession = Depends(get_db),
) -> MockUser:
    """Get the current authenticated user.

    This is a wrapper around the mock authentication system that will
    be replaced with real JWT token validation in the future.

    Args:
        db: Database session from dependency injection

    Returns:
        MockUser: The current authenticated user

    Raises:
        HTTPException: 401 if authentication fails
    """
    # For now, delegate to mock auth
    # In the future, this would decode JWT token and fetch user
    return await get_mock_user(db)


async def get_current_active_user(
    current_user: MockUser = Depends(get_current_user),
) -> MockUser:
    """Ensure the current user is active.

    Args:
        current_user: The authenticated user from get_current_user

    Returns:
        MockUser: The active user

    Raises:
        HTTPException: 403 if user is inactive
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )
    return current_user


async def get_current_user_optional(
    db: AsyncSession = Depends(get_db),
) -> MockUser | None:
    """Get the current user if authenticated, None otherwise.

    This dependency is useful for endpoints that have different behavior
    for authenticated vs unauthenticated users, but don't require auth.

    Args:
        db: Database session from dependency injection

    Returns:
        Optional[MockUser]: The current user if authenticated, None otherwise
    """
    try:
        # In real implementation, this would check for JWT token presence
        # For now, we'll return None to simulate unauthenticated access
        # This allows testing of public endpoints
        return None
    except Exception:
        # Any auth errors should return None for optional auth
        return None


class RequireRole:
    """Dependency class for role-based access control.

    This class creates a dependency that ensures the current user has
    at least the specified role level before allowing access.

    Example:
        @router.get("/admin", dependencies=[Depends(RequireRole(UserRole.ADMIN))])
        async def admin_only():
            return {"message": "Admin access granted"}

        # Or use directly in function signature
        @router.get("/manager")
        async def manager_endpoint(
            current_user: MockUser = Depends(RequireRole(UserRole.MANAGER))
        ):
            return {"user": current_user.email, "role": current_user.role}
    """

    def __init__(self, minimum_role: UserRole):
        """Initialize with the minimum required role.

        Args:
            minimum_role: The minimum role required for access
        """
        self.minimum_role = minimum_role

    async def __call__(
        self,
        current_user: MockUser = Depends(get_current_active_user),
    ) -> MockUser:
        """Check if the current user has the required role.

        Args:
            current_user: The authenticated active user

        Returns:
            MockUser: The user if they have sufficient permissions

        Raises:
            HTTPException: 403 if user lacks required role
        """
        if not current_user.has_permission(self.minimum_role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {self.minimum_role} role or higher"
            )
        return current_user


# Convenience dependencies for common role checks
require_admin = RequireRole(UserRole.ADMIN)
require_manager = RequireRole(UserRole.MANAGER)
require_user = RequireRole(UserRole.USER)
