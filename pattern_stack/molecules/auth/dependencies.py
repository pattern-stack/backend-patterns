"""Mock authentication dependencies for development.

This module provides temporary mock authentication until the full auth system
is implemented. It uses the existing User model from features/users.

IMPORTANT: This is a mock authentication system that does NOT verify passwords.
It automatically creates and returns users without any actual authentication.
The hashed_password field is populated with a placeholder value since it's required
by the database schema, but it is NOT used for authentication in this mock system.
"""

from enum import Enum
from typing import Any

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.data.session import get_db
from pattern_stack.features.users.models import User


class UserRole(str, Enum):
    """User roles for permission-based access control."""

    ADMIN = "admin"
    MANAGER = "manager"
    USER = "user"
    GUEST = "guest"


class MockUser:
    """Mock user with role information for testing."""

    def __init__(self, user: User, role: UserRole = UserRole.USER):
        self.id = user.id
        self.email = user.email
        self.username = user.username
        self.full_name = user.full_name
        self.is_active = user.is_active
        self.role = role
        self._db_user = user

    @property
    def is_admin(self) -> bool:
        """Check if user has admin role."""
        return self.role == UserRole.ADMIN

    @property
    def is_manager(self) -> bool:
        """Check if user has manager role or higher."""
        return self.role in [UserRole.ADMIN, UserRole.MANAGER]

    def has_permission(self, required_role: UserRole) -> bool:
        """Check if user has required permission level."""
        role_hierarchy = {
            UserRole.GUEST: 0,
            UserRole.USER: 1,
            UserRole.MANAGER: 2,
            UserRole.ADMIN: 3,
        }
        return role_hierarchy.get(self.role, 0) >= role_hierarchy.get(required_role, 0)


async def get_current_user(db: AsyncSession = Depends(get_db)) -> MockUser:
    """Get the current mock user.

    For development, this returns a test user with USER role.
    In production, this would validate JWT tokens and return the authenticated user.
    """
    # For now, we'll fetch or create a test user
    result = await db.execute(select(User).where(User.email == "test@example.com"))
    user = result.scalar_one_or_none()

    if not user:
        # Create test user if it doesn't exist
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="not_used_in_mock_auth",  # Placeholder - auth is mocked
            full_name="Test User",
            is_active=True,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

    return MockUser(user, role=UserRole.USER)


async def get_current_active_user(
    current_user: MockUser = Depends(get_current_user),
) -> MockUser:
    """Ensure the current user is active."""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user"
        )
    return current_user


async def get_admin_user(
    current_user: MockUser = Depends(get_current_active_user),
) -> MockUser:
    """Get current user and verify admin role."""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions"
        )
    return current_user


async def get_manager_user(
    current_user: MockUser = Depends(get_current_active_user),
) -> MockUser:
    """Get current user and verify manager role or higher."""
    if not current_user.is_manager:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Manager permissions required"
        )
    return current_user


def require_role(minimum_role: UserRole) -> Any:
    """Dependency factory for role-based access control.

    Usage:
        @router.get("/admin-only", dependencies=[Depends(require_role(UserRole.ADMIN))])
        async def admin_endpoint():
            ...
    """

    async def role_checker(
        current_user: MockUser = Depends(get_current_active_user),
    ) -> MockUser:
        if not current_user.has_permission(minimum_role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {minimum_role} role or higher",
            )
        return current_user

    return role_checker


# Test user fixtures for different roles
async def get_test_admin_user(db: AsyncSession = Depends(get_db)) -> MockUser:
    """Get a test user with admin role for testing."""
    result = await db.execute(select(User).where(User.email == "admin@example.com"))
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            email="admin@example.com",
            username="adminuser",
            hashed_password="not_used_in_mock_auth",  # Placeholder - auth is mocked
            full_name="Admin User",
            is_active=True,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

    return MockUser(user, role=UserRole.ADMIN)


async def get_test_manager_user(db: AsyncSession = Depends(get_db)) -> MockUser:
    """Get a test user with manager role for testing."""
    result = await db.execute(select(User).where(User.email == "manager@example.com"))
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            email="manager@example.com",
            username="manageruser",
            hashed_password="not_used_in_mock_auth",  # Placeholder - auth is mocked
            full_name="Manager User",
            is_active=True,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

    return MockUser(user, role=UserRole.MANAGER)
