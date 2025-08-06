"""Tests for RBAC permissions and role utilities."""

from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from pattern_stack.atoms.security.permissions import (
    check_permissions,
    expand_permission_groups,
    has_role_or_higher,
    require_permission,
    require_role,
)


class TestPermissionDecorators:
    """Test permission decorator functions."""

    def test_require_permission_sync_with_permission(self):
        """Test sync function with required permission."""

        @require_permission("users:read")
        def test_func(**kwargs):
            return "success"

        # User with permission
        user = MagicMock()
        user.permissions = ["users:read"]
        result = test_func(current_user=user)  # type: ignore[no-untyped-call]
        assert result == "success"

        # User without permission
        user.permissions = []
        with pytest.raises(HTTPException) as exc_info:
            test_func(current_user=user)  # type: ignore[no-untyped-call]
        assert exc_info.value.status_code == 403

        # No user
        with pytest.raises(HTTPException) as exc_info:
            test_func()  # type: ignore[no-untyped-call]
        assert exc_info.value.status_code == 401

    def test_require_permission_sync_admin_bypass(self):
        """Test admin bypass for permission checks."""

        @require_permission("users:delete")
        def test_func(**kwargs):
            return "success"

        # User with admin:all permission
        user = MagicMock()
        user.permissions = ["admin:all"]
        result = test_func(current_user=user)  # type: ignore[no-untyped-call]
        assert result == "success"

    @pytest.mark.asyncio
    async def test_require_permission_async_with_permission(self):
        """Test async function with required permission."""

        @require_permission("content:create")
        async def test_func(**kwargs):
            return "async_success"

        # User with permission
        user = MagicMock()
        user.permissions = ["content:create"]
        result = await test_func(current_user=user)  # type: ignore[no-untyped-call]
        assert result == "async_success"

        # User without permission
        user.permissions = []
        with pytest.raises(HTTPException) as exc_info:
            await test_func(current_user=user)  # type: ignore[no-untyped-call]
        assert exc_info.value.status_code == 403

    def test_require_role_sync_with_role(self):
        """Test sync function with required role."""

        @require_role("admin")
        def test_func(**kwargs):
            return "success"

        # User with role
        user = MagicMock()
        user.roles = ["admin"]
        user.is_superuser = False
        result = test_func(current_user=user)  # type: ignore[no-untyped-call]
        assert result == "success"

        # User without role
        user.roles = []
        with pytest.raises(HTTPException) as exc_info:
            test_func(current_user=user)  # type: ignore[no-untyped-call]
        assert exc_info.value.status_code == 403

    def test_require_role_superuser_bypass(self):
        """Test superuser bypass for role checks."""

        @require_role("admin")
        def test_func(**kwargs):
            return "success"

        # User with superuser flag
        user = MagicMock()
        user.roles = []
        user.is_superuser = True
        result = test_func(current_user=user)  # type: ignore[no-untyped-call]
        assert result == "success"

        # User with superuser role
        user.roles = ["superuser"]
        user.is_superuser = False
        result = test_func(current_user=user)  # type: ignore[no-untyped-call]
        assert result == "success"

    @pytest.mark.asyncio
    async def test_require_role_async_with_role(self):
        """Test async function with required role."""

        @require_role("moderator")
        async def test_func(**kwargs):
            return "async_success"

        # User with role
        user = MagicMock()
        user.roles = ["moderator"]
        user.is_superuser = False
        result = await test_func(current_user=user)  # type: ignore[no-untyped-call]
        assert result == "async_success"

        # User without role
        user.roles = ["viewer"]
        with pytest.raises(HTTPException) as exc_info:
            await test_func(current_user=user)  # type: ignore[no-untyped-call]
        assert exc_info.value.status_code == 403


class TestPermissionChecks:
    """Test permission checking functions."""

    def test_check_permissions_with_required_permissions(self):
        """Test checking required permissions."""
        user = MagicMock()
        user.permissions = ["users:read", "users:write"]
        user.is_superuser = False

        # Has all required permissions
        assert check_permissions(user, required_permissions=["users:read"])
        assert check_permissions(user, required_permissions=["users:read", "users:write"])

        # Missing permission
        assert not check_permissions(user, required_permissions=["users:delete"])

        # Require all
        assert check_permissions(
            user,
            required_permissions=["users:read", "users:write"],
            require_all=True
        )
        assert not check_permissions(
            user,
            required_permissions=["users:read", "users:delete"],
            require_all=True
        )

    def test_check_permissions_with_required_roles(self):
        """Test checking required roles."""
        user = MagicMock()
        user.roles = ["editor", "viewer"]
        user.is_superuser = False

        # Has required role
        assert check_permissions(user, required_roles=["editor"])
        assert check_permissions(user, required_roles=["viewer", "editor"])

        # Missing role
        assert not check_permissions(user, required_roles=["admin"])

        # Require all roles
        assert check_permissions(
            user,
            required_roles=["editor", "viewer"],
            require_all=True
        )
        assert not check_permissions(
            user,
            required_roles=["editor", "admin"],
            require_all=True
        )

    def test_check_permissions_superuser_bypass(self):
        """Test superuser bypass in permission checks."""
        user = MagicMock()
        user.permissions = []
        user.roles = []
        user.is_superuser = True

        # Superuser bypasses all checks
        assert check_permissions(user, required_permissions=["any:permission"])
        assert check_permissions(user, required_roles=["any_role"])

    def test_check_permissions_admin_all_bypass(self):
        """Test admin:all permission bypass."""
        user = MagicMock()
        user.permissions = ["admin:all"]
        user.roles = []
        user.is_superuser = False

        # admin:all bypasses permission checks
        assert check_permissions(user, required_permissions=["any:permission"])
        # But not role checks
        assert not check_permissions(user, required_roles=["admin"])

    def test_check_permissions_no_user(self):
        """Test permission check with no user."""
        assert not check_permissions(None, required_permissions=["users:read"])
        assert not check_permissions(None, required_roles=["admin"])


class TestRoleHierarchy:
    """Test role hierarchy functions."""

    def test_has_role_or_higher_direct_role(self):
        """Test user has the exact required role."""
        user = MagicMock()
        user.roles = ["editor"]

        assert has_role_or_higher(user, "editor")
        assert not has_role_or_higher(user, "admin")

    def test_has_role_or_higher_with_hierarchy(self):
        """Test role hierarchy checking."""
        user = MagicMock()

        # Admin has moderator, editor, viewer roles
        user.roles = ["admin"]
        assert has_role_or_higher(user, "moderator")
        assert has_role_or_higher(user, "editor")
        assert has_role_or_higher(user, "viewer")
        assert not has_role_or_higher(user, "superuser")

        # Moderator has editor and viewer roles
        user.roles = ["moderator"]
        assert has_role_or_higher(user, "editor")
        assert has_role_or_higher(user, "viewer")
        assert not has_role_or_higher(user, "admin")

        # Superuser has all roles
        user.roles = ["superuser"]
        assert has_role_or_higher(user, "admin")
        assert has_role_or_higher(user, "moderator")
        assert has_role_or_higher(user, "editor")
        assert has_role_or_higher(user, "viewer")

    def test_has_role_or_higher_no_user(self):
        """Test role hierarchy with no user."""
        assert not has_role_or_higher(None, "viewer")


class TestPermissionGroups:
    """Test permission group expansion."""

    def test_expand_permission_groups_basic(self):
        """Test expanding basic permission groups."""
        permissions = ["users:read", "content:write"]
        expanded = expand_permission_groups(permissions)

        assert "users:read" in expanded
        assert "content:write" in expanded
        assert len(expanded) == 2

    def test_expand_permission_groups_with_groups(self):
        """Test expanding permission groups."""
        permissions = ["users:all"]
        expanded = expand_permission_groups(permissions)

        assert "users:create" in expanded
        assert "users:read" in expanded
        assert "users:update" in expanded
        assert "users:delete" in expanded

    def test_expand_permission_groups_with_wildcard(self):
        """Test expanding admin:all wildcard."""
        permissions = ["admin:all"]
        expanded = expand_permission_groups(permissions)

        assert expanded == {"*"}

    def test_expand_permission_groups_mixed(self):
        """Test expanding mixed permissions and groups."""
        permissions = ["users:all", "custom:permission"]
        expanded = expand_permission_groups(permissions)

        assert "users:create" in expanded
        assert "users:read" in expanded
        assert "users:update" in expanded
        assert "users:delete" in expanded
        assert "custom:permission" in expanded
