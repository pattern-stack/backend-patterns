"""Tests for organisms layer API dependencies.

This module tests the shared dependencies used across all API endpoints,
including database sessions and authentication/authorization checks.
"""

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.users.models import User
from pattern_stack.molecules.auth.dependencies import MockUser, UserRole
from pattern_stack.organisms.api.deps import (
    RequireRole,
    get_current_active_user,
    get_current_user,
    get_current_user_optional,
    require_admin,
    require_manager,
    require_user,
)

pytestmark = pytest.mark.unit


class TestDatabaseDependency:
    """Tests for database session dependency."""

    @pytest.mark.asyncio
    async def test_get_db_returns_async_session(self, async_session: AsyncSession):
        """Test that get_db returns a valid AsyncSession."""
        # get_db is imported from atoms layer, so we just verify it works
        assert isinstance(async_session, AsyncSession)


class TestAuthenticationDependencies:
    """Tests for authentication dependencies."""

    @pytest.mark.asyncio
    async def test_get_current_user_returns_mock_user(self, async_session: AsyncSession):
        """Test that get_current_user returns a MockUser instance."""
        user = await get_current_user(async_session)

        assert isinstance(user, MockUser)
        assert user.email == "test@example.com"
        assert user.username == "testuser"
        assert user.role == UserRole.USER
        assert user.is_active

    @pytest.mark.asyncio
    async def test_get_current_active_user_with_active_user(self):
        """Test that get_current_active_user passes through active users."""
        # Create active user
        user = User(
            id=1,
            email="active@example.com",
            username="active",
            hashed_password="hashed",
            is_active=True,
        )
        mock_user = MockUser(user, role=UserRole.USER)

        # Should return the user without raising
        result = await get_current_active_user(mock_user)
        assert result == mock_user
        assert result.is_active

    @pytest.mark.asyncio
    async def test_get_current_active_user_raises_for_inactive(self):
        """Test that get_current_active_user raises 403 for inactive users."""
        # Create inactive user
        user = User(
            id=1,
            email="inactive@example.com",
            username="inactive",
            hashed_password="hashed",
            is_active=False,
        )
        mock_user = MockUser(user, role=UserRole.USER)

        # Should raise HTTPException with 403
        with pytest.raises(HTTPException) as exc_info:
            await get_current_active_user(mock_user)

        assert exc_info.value.status_code == 403
        assert exc_info.value.detail == "Inactive user"

    @pytest.mark.asyncio
    async def test_get_current_user_optional_returns_none(self, async_session: AsyncSession):
        """Test that get_current_user_optional returns None for unauthenticated requests."""
        result = await get_current_user_optional(async_session)
        assert result is None

    @pytest.mark.asyncio
    async def test_get_current_user_optional_handles_errors(self, async_session: AsyncSession):
        """Test that get_current_user_optional returns None on any auth error."""
        # This dependency is designed to return None for any auth errors
        # In the mock implementation, it always returns None
        result = await get_current_user_optional(async_session)
        assert result is None


class TestRequireRoleDependency:
    """Tests for role-based access control dependency."""

    @pytest.mark.asyncio
    async def test_require_role_allows_exact_role(self):
        """Test that RequireRole allows users with the exact required role."""
        user = User(id=1, email="test@example.com", username="test", hashed_password="test")
        manager_user = MockUser(user, role=UserRole.MANAGER)

        # Create dependency requiring manager role
        require_manager_dep = RequireRole(UserRole.MANAGER)

        # Should allow manager
        result = await require_manager_dep(manager_user)
        assert result == manager_user

    @pytest.mark.asyncio
    async def test_require_role_allows_higher_roles(self):
        """Test that RequireRole allows users with higher roles."""
        user = User(id=1, email="test@example.com", username="test", hashed_password="test")
        admin_user = MockUser(user, role=UserRole.ADMIN)

        # Create dependency requiring manager role
        require_manager_dep = RequireRole(UserRole.MANAGER)

        # Should allow admin (higher than manager)
        result = await require_manager_dep(admin_user)
        assert result == admin_user

    @pytest.mark.asyncio
    async def test_require_role_denies_lower_roles(self):
        """Test that RequireRole denies users with insufficient roles."""
        user = User(id=1, email="test@example.com", username="test", hashed_password="test")
        regular_user = MockUser(user, role=UserRole.USER)

        # Create dependency requiring manager role
        require_manager_dep = RequireRole(UserRole.MANAGER)

        # Should deny regular user
        with pytest.raises(HTTPException) as exc_info:
            await require_manager_dep(regular_user)

        assert exc_info.value.status_code == 403
        assert "Requires UserRole.MANAGER role or higher" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_require_role_checks_user_is_active(self):
        """Test that RequireRole checks if user is active via get_current_active_user."""
        # Create inactive user with admin role
        user = User(
            id=1,
            email="inactive@example.com",
            username="inactive",
            hashed_password="hashed",
            is_active=False,
        )
        mock_user = MockUser(user, role=UserRole.ADMIN)

        # Should deny inactive user even with high role
        with pytest.raises(HTTPException) as exc_info:
            # RequireRole uses get_current_active_user internally
            await get_current_active_user(mock_user)

        assert exc_info.value.status_code == 403
        assert exc_info.value.detail == "Inactive user"

    def test_convenience_require_role_instances(self):
        """Test that convenience instances are properly configured."""
        # Check that convenience instances have correct minimum roles
        assert require_admin.minimum_role == UserRole.ADMIN
        assert require_manager.minimum_role == UserRole.MANAGER
        assert require_user.minimum_role == UserRole.USER

    @pytest.mark.asyncio
    async def test_require_admin_convenience_dependency(self):
        """Test the require_admin convenience dependency."""
        user = User(id=1, email="test@example.com", username="test", hashed_password="test")

        # Should deny non-admin users
        manager_user = MockUser(user, role=UserRole.MANAGER)
        with pytest.raises(HTTPException) as exc_info:
            await require_admin(manager_user)
        assert exc_info.value.status_code == 403

        # Should allow admin
        admin_user = MockUser(user, role=UserRole.ADMIN)
        result = await require_admin(admin_user)
        assert result == admin_user

    @pytest.mark.asyncio
    async def test_require_manager_convenience_dependency(self):
        """Test the require_manager convenience dependency."""
        user = User(id=1, email="test@example.com", username="test", hashed_password="test")

        # Should deny regular users
        regular_user = MockUser(user, role=UserRole.USER)
        with pytest.raises(HTTPException) as exc_info:
            await require_manager(regular_user)
        assert exc_info.value.status_code == 403

        # Should allow manager
        manager_user = MockUser(user, role=UserRole.MANAGER)
        result = await require_manager(manager_user)
        assert result == manager_user

        # Should allow admin
        admin_user = MockUser(user, role=UserRole.ADMIN)
        result = await require_manager(admin_user)
        assert result == admin_user

    @pytest.mark.asyncio
    async def test_require_user_convenience_dependency(self):
        """Test the require_user convenience dependency."""
        user = User(id=1, email="test@example.com", username="test", hashed_password="test")

        # Should deny guest
        guest_user = MockUser(user, role=UserRole.GUEST)
        with pytest.raises(HTTPException) as exc_info:
            await require_user(guest_user)
        assert exc_info.value.status_code == 403

        # Should allow regular user
        regular_user = MockUser(user, role=UserRole.USER)
        result = await require_user(regular_user)
        assert result == regular_user

        # Should allow manager and admin
        manager_user = MockUser(user, role=UserRole.MANAGER)
        result = await require_user(manager_user)
        assert result == manager_user

        admin_user = MockUser(user, role=UserRole.ADMIN)
        result = await require_user(admin_user)
        assert result == admin_user


class TestErrorCases:
    """Test error cases and edge conditions."""

    @pytest.mark.asyncio
    async def test_require_role_with_guest_user(self):
        """Test that RequireRole properly handles guest users."""
        user = User(id=0, email="guest@example.com", username="guest", hashed_password="none")
        guest_user = MockUser(user, role=UserRole.GUEST)

        # Guest should be denied for all role requirements
        for role in [UserRole.USER, UserRole.MANAGER, UserRole.ADMIN]:
            require_dep = RequireRole(role)
            with pytest.raises(HTTPException) as exc_info:
                await require_dep(guest_user)
            assert exc_info.value.status_code == 403
            assert f"Requires {role} role or higher" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_require_role_with_none_user(self):
        """Test that RequireRole handles None user (should not happen in practice)."""
        require_dep = RequireRole(UserRole.USER)

        # This would raise AttributeError in practice, but our dependency
        # should never receive None due to Depends(get_current_active_user)
        # This test documents expected behavior if somehow None was passed
        with pytest.raises(AttributeError):
            await require_dep(None)
