"""Integration tests for player API endpoints with authentication.

This module tests player endpoints with different user roles using
dependency overrides for authentication.
"""

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.features.users.models import User
from app.molecules.auth.dependencies import MockUser, UserRole, get_current_user
from app.organisms.api.deps import get_current_active_user
from main import app

pytestmark = pytest.mark.integration


def create_mock_user(role: UserRole) -> MockUser:
    """Create a mock user with specified role."""
    user = User(
        id=1,
        email=f"{role.value}@example.com",
        username=f"{role.value}user",
        hashed_password="not_used",
        full_name=f"{role.value.title()} User",
        is_active=True,
    )
    return MockUser(user, role=role)


@pytest.fixture
def admin_client(client: TestClient) -> TestClient:
    """Create test client with admin user."""
    admin_user = create_mock_user(UserRole.ADMIN)

    async def override_get_current_user():
        return admin_user

    async def override_get_current_active_user():
        return admin_user

    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_current_active_user] = override_get_current_active_user

    yield client

    # Clean up overrides
    app.dependency_overrides.clear()


@pytest.fixture
def manager_client(client: TestClient) -> TestClient:
    """Create test client with manager user."""
    manager_user = create_mock_user(UserRole.MANAGER)

    async def override_get_current_user():
        return manager_user

    async def override_get_current_active_user():
        return manager_user

    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_current_active_user] = override_get_current_active_user

    yield client

    # Clean up overrides
    app.dependency_overrides.clear()


@pytest.fixture
def user_client(client: TestClient) -> TestClient:
    """Create test client with regular user."""
    regular_user = create_mock_user(UserRole.USER)

    async def override_get_current_user():
        return regular_user

    async def override_get_current_active_user():
        return regular_user

    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_current_active_user] = override_get_current_active_user

    yield client

    # Clean up overrides
    app.dependency_overrides.clear()


class TestPlayerCreateAuth:
    """Test player creation with different roles."""

    def test_create_player_as_admin(self, admin_client: TestClient):
        """Test that admins can create players."""
        import time
        # Use timestamp to ensure unique IDs
        unique_id = int(time.time() * 1000) % 1000000

        player_data = {
            "name": "Admin Created Player",
            "nba_player_id": 10000 + unique_id,
            "team": "LAL",
            "positions": ["PG"],
        }

        response = admin_client.post("/api/v1/players", json=player_data)

        if response.status_code != status.HTTP_201_CREATED:
            print(f"Response status: {response.status_code}")
            print(f"Response body: {response.json()}")

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "Admin Created Player"
        assert data["team"] == "LAL"
        assert "PG" in data["positions"]

    def test_create_player_as_manager(self, manager_client: TestClient):
        """Test that managers can create players."""
        import time
        unique_id = int(time.time() * 1000) % 1000000 + 1

        player_data = {
            "name": "Manager Created Player",
            "nba_player_id": 20000 + unique_id,
            "team": "BOS",
            "positions": ["SG"],
        }

        response = manager_client.post("/api/v1/players", json=player_data)

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "Manager Created Player"

    def test_create_player_as_user_forbidden(self, user_client: TestClient):
        """Test that regular users cannot create players."""
        import time
        unique_id = int(time.time() * 1000) % 1000000 + 2

        player_data = {
            "name": "User Attempted Player",
            "nba_player_id": 30000 + unique_id,
            "team": "CHI",
            "positions": ["C"],
        }

        response = user_client.post("/api/v1/players", json=player_data)

        assert response.status_code == status.HTTP_403_FORBIDDEN
        data = response.json()
        assert "error" in data
        assert "role" in data["error"]["message"].lower()


class TestPlayerUpdateAuth:
    """Test player updates with different roles."""

    def test_update_player_as_admin(self, admin_client: TestClient):
        """Test that admins can update players."""
        update_data = {"team": "MIA", "jersey_number": "99"}

        # This will fail with 404 since no player exists, but that's OK
        # We're testing auth, not data existence
        response = admin_client.put("/api/v1/players/1", json=update_data)

        # 404 is expected (no player), but not 403 (forbidden)
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_update_player_as_manager(self, manager_client: TestClient):
        """Test that managers can update players."""
        update_data = {"team": "LAL"}

        response = manager_client.put("/api/v1/players/1", json=update_data)

        # 404 is expected (no player), but not 403 (forbidden)
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_update_player_as_user_forbidden(self, user_client: TestClient):
        """Test that regular users cannot update players."""
        update_data = {"team": "GSW"}

        response = user_client.put("/api/v1/players/1", json=update_data)

        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestPlayerDeleteAuth:
    """Test player deletion with different roles."""

    def test_delete_player_as_admin(self, admin_client: TestClient):
        """Test that only admins can delete players."""
        response = admin_client.delete("/api/v1/players/1")

        # 404 is expected (no player), but not 403 (forbidden)
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_player_as_manager_forbidden(self, manager_client: TestClient):
        """Test that managers cannot delete players."""
        response = manager_client.delete("/api/v1/players/1")

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_delete_player_as_user_forbidden(self, user_client: TestClient):
        """Test that regular users cannot delete players."""
        response = user_client.delete("/api/v1/players/1")

        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestBulkImportAuth:
    """Test bulk import with different roles."""

    def test_bulk_import_as_admin(self, admin_client: TestClient):
        """Test that only admins can bulk import."""
        csv_content = """name,nba_player_id,team,position
Test Player,99999,LAL,PG"""

        files = {"file": ("players.csv", csv_content.encode(), "text/csv")}

        response = admin_client.post("/api/v1/players/import", files=files)

        # Should get 202 Accepted
        assert response.status_code == status.HTTP_202_ACCEPTED
        data = response.json()
        assert data["status"] == "accepted"

    def test_bulk_import_as_manager_forbidden(self, manager_client: TestClient):
        """Test that managers cannot bulk import."""
        files = {"file": ("players.csv", b"test", "text/csv")}

        response = manager_client.post("/api/v1/players/import", files=files)

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_bulk_import_invalid_file_type(self, admin_client: TestClient):
        """Test that non-CSV files are rejected."""
        files = {"file": ("players.txt", b"not csv", "text/plain")}

        response = admin_client.post("/api/v1/players/import", files=files)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert "CSV" in data["error"]["message"]
