"""Tests for mock authentication dependencies."""

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.users.models import User
from pattern_stack.molecules.auth.dependencies import (
    MockUser,
    UserRole,
    get_admin_user,
    get_current_active_user,
    get_current_user,
    get_manager_user,
    get_test_admin_user,
    get_test_manager_user,
    require_role,
)

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_mock_user_initialization():
    """Test MockUser initialization and properties."""
    # Create a test user
    user = User(
        id=1,
        email="test@example.com",
        username="testuser",
        hashed_password="hashed",
        full_name="Test User",
        is_active=True,
    )

    # Create MockUser with different roles
    mock_user = MockUser(user, role=UserRole.USER)
    assert mock_user.id == 1
    assert mock_user.email == "test@example.com"
    assert mock_user.username == "testuser"
    assert mock_user.role == UserRole.USER
    assert not mock_user.is_admin
    assert not mock_user.is_manager

    # Test admin role
    admin_user = MockUser(user, role=UserRole.ADMIN)
    assert admin_user.is_admin
    assert admin_user.is_manager  # Admin has manager permissions too

    # Test manager role
    manager_user = MockUser(user, role=UserRole.MANAGER)
    assert not manager_user.is_admin
    assert manager_user.is_manager


def test_mock_user_has_permission():
    """Test permission hierarchy checking."""
    user = User(id=1, email="test@example.com", username="test", hashed_password="test")

    # Guest user
    guest = MockUser(user, role=UserRole.GUEST)
    assert guest.has_permission(UserRole.GUEST)
    assert not guest.has_permission(UserRole.USER)
    assert not guest.has_permission(UserRole.MANAGER)
    assert not guest.has_permission(UserRole.ADMIN)

    # Regular user
    regular = MockUser(user, role=UserRole.USER)
    assert regular.has_permission(UserRole.GUEST)
    assert regular.has_permission(UserRole.USER)
    assert not regular.has_permission(UserRole.MANAGER)
    assert not regular.has_permission(UserRole.ADMIN)

    # Manager
    manager = MockUser(user, role=UserRole.MANAGER)
    assert manager.has_permission(UserRole.GUEST)
    assert manager.has_permission(UserRole.USER)
    assert manager.has_permission(UserRole.MANAGER)
    assert not manager.has_permission(UserRole.ADMIN)

    # Admin
    admin = MockUser(user, role=UserRole.ADMIN)
    assert admin.has_permission(UserRole.GUEST)
    assert admin.has_permission(UserRole.USER)
    assert admin.has_permission(UserRole.MANAGER)
    assert admin.has_permission(UserRole.ADMIN)


@pytest.mark.asyncio
async def test_get_current_user_creates_user_if_not_exists(async_session: AsyncSession):
    """Test that get_current_user creates a test user if it doesn't exist."""
    # First call should create the user
    mock_user = await get_current_user(async_session)

    assert mock_user.email == "test@example.com"
    assert mock_user.username == "testuser"
    assert mock_user.role == UserRole.USER
    assert mock_user.is_active

    # Second call should return the same user
    mock_user2 = await get_current_user(async_session)
    assert mock_user2.id == mock_user.id


@pytest.mark.asyncio
async def test_get_current_active_user_with_active_user():
    """Test that get_current_active_user returns active users."""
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
async def test_get_current_active_user_raises_for_inactive():
    """Test that get_current_active_user raises exception for inactive users."""
    # Create inactive user
    user = User(
        id=1,
        email="inactive@example.com",
        username="inactive",
        hashed_password="hashed",
        is_active=False,
    )
    mock_user = MockUser(user, role=UserRole.USER)

    # Should raise HTTPException
    with pytest.raises(HTTPException) as exc_info:
        await get_current_active_user(mock_user)

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Inactive user"


@pytest.mark.asyncio
async def test_get_admin_user_validates_role():
    """Test that get_admin_user only allows admin users."""
    user = User(id=1, email="test@example.com", username="test", hashed_password="test")

    # Non-admin should raise exception
    regular_user = MockUser(user, role=UserRole.USER)
    with pytest.raises(HTTPException) as exc_info:
        await get_admin_user(regular_user)
    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Not enough permissions"

    # Manager should also raise exception
    manager_user = MockUser(user, role=UserRole.MANAGER)
    with pytest.raises(HTTPException) as exc_info:
        await get_admin_user(manager_user)
    assert exc_info.value.status_code == 403

    # Admin should pass
    admin_user = MockUser(user, role=UserRole.ADMIN)
    result = await get_admin_user(admin_user)
    assert result == admin_user


@pytest.mark.asyncio
async def test_get_manager_user_validates_role():
    """Test that get_manager_user allows manager and admin users."""
    user = User(id=1, email="test@example.com", username="test", hashed_password="test")

    # Regular user should raise exception
    regular_user = MockUser(user, role=UserRole.USER)
    with pytest.raises(HTTPException) as exc_info:
        await get_manager_user(regular_user)
    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Manager permissions required"

    # Manager should pass
    manager_user = MockUser(user, role=UserRole.MANAGER)
    result = await get_manager_user(manager_user)
    assert result == manager_user

    # Admin should also pass (has manager permissions)
    admin_user = MockUser(user, role=UserRole.ADMIN)
    result = await get_manager_user(admin_user)
    assert result == admin_user


@pytest.mark.asyncio
async def test_require_role_factory():
    """Test the require_role dependency factory."""
    user = User(id=1, email="test@example.com", username="test", hashed_password="test")

    # Create a dependency that requires MANAGER role
    manager_required = require_role(UserRole.MANAGER)

    # Test with regular user - should raise
    regular_user = MockUser(user, role=UserRole.USER)
    with pytest.raises(HTTPException) as exc_info:
        await manager_required(regular_user)
    assert exc_info.value.status_code == 403
    assert "Requires UserRole.MANAGER role or higher" in exc_info.value.detail

    # Test with manager - should pass
    manager_user = MockUser(user, role=UserRole.MANAGER)
    result = await manager_required(manager_user)
    assert result == manager_user

    # Test with admin - should pass
    admin_user = MockUser(user, role=UserRole.ADMIN)
    result = await manager_required(admin_user)
    assert result == admin_user


@pytest.mark.asyncio
async def test_test_user_fixtures(async_session: AsyncSession):
    """Test the test user fixture functions."""
    # Test admin fixture
    admin = await get_test_admin_user(async_session)
    assert admin.email == "admin@example.com"
    assert admin.username == "adminuser"
    assert admin.role == UserRole.ADMIN
    assert admin.is_admin

    # Test manager fixture
    manager = await get_test_manager_user(async_session)
    assert manager.email == "manager@example.com"
    assert manager.username == "manageruser"
    assert manager.role == UserRole.MANAGER
    assert manager.is_manager
    assert not manager.is_admin

    # Calling again should return existing users
    admin2 = await get_test_admin_user(async_session)
    assert admin2.id == admin.id

    manager2 = await get_test_manager_user(async_session)
    assert manager2.id == manager.id
