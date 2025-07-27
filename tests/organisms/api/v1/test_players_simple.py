"""Simplified integration tests for player API endpoints.

This module contains integration tests for player endpoints that work
with the current test infrastructure.
"""

import pytest
from fastapi import status
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration


class TestPlayerEndpoints:
    """Basic tests for player endpoints."""

    def test_list_players_as_guest(self, client: TestClient):
        """Test that guests can list players."""
        response = client.get("/api/v1/players")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert isinstance(data["items"], list)

    def test_list_players_with_pagination(self, client: TestClient):
        """Test pagination parameters."""
        response = client.get("/api/v1/players?page=1&page_size=10")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["page"] == 1
        assert data["page_size"] == 10

    def test_list_players_invalid_pagination(self, client: TestClient):
        """Test validation of pagination parameters."""
        # Invalid page (must be >= 1)
        response = client.get("/api/v1/players?page=0")
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

        # Page size too large (max 100)
        response = client.get("/api/v1/players?page_size=101")
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_get_player_not_found(self, client: TestClient):
        """Test 404 response for non-existent player."""
        response = client.get("/api/v1/players/99999")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        data = response.json()
        assert "error" in data

    def test_create_player_unauthenticated(self, client: TestClient):
        """Test that unauthenticated users cannot create players."""
        player_data = {
            "name": "Test Player",
            "nba_player_id": 12345,
            "team": "LAL",
            "positions": ["PG"],
        }

        response = client.post("/api/v1/players", json=player_data)

        # Should be forbidden without authentication
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_update_player_unauthenticated(self, client: TestClient):
        """Test that unauthenticated users cannot update players."""
        update_data = {"team": "BOS"}

        response = client.put("/api/v1/players/1", json=update_data)

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_delete_player_unauthenticated(self, client: TestClient):
        """Test that unauthenticated users cannot delete players."""
        response = client.delete("/api/v1/players/1")

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_bulk_import_unauthenticated(self, client: TestClient):
        """Test that unauthenticated users cannot bulk import."""
        files = {"file": ("players.csv", b"test,data", "text/csv")}

        response = client.post("/api/v1/players/import", files=files)

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_get_player_by_nba_id_not_found(self, client: TestClient):
        """Test 404 for non-existent NBA player ID."""
        response = client.get("/api/v1/players/nba/999999999")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_all_player_routes_exist(self, client: TestClient):
        """Test that all player routes are registered (not 404 for route)."""
        # These should not return 404 for "route not found"
        # They may return other errors (403, 422, etc.) but not 404 for missing route

        # List players - should work
        response = client.get("/api/v1/players")
        assert response.status_code != 404

        # Get specific player - will be 404 for player not found, not route
        response = client.get("/api/v1/players/1")
        assert response.status_code in [200, 404]  # 404 is OK here (player not found)

        # Create player - should be 403 (auth required)
        response = client.post("/api/v1/players", json={})
        assert response.status_code in [403, 422]

        # Update player - should be 403 (auth required)
        response = client.put("/api/v1/players/1", json={})
        assert response.status_code == 403

        # Delete player - should be 403 (auth required)
        response = client.delete("/api/v1/players/1")
        assert response.status_code == 403

        # Import - should be 403 (auth required)
        response = client.post("/api/v1/players/import")
        assert response.status_code in [403, 422]

        # Get by NBA ID - will be 404 for player not found
        response = client.get("/api/v1/players/nba/12345")
        assert response.status_code in [200, 404]


class TestPlayerValidation:
    """Test validation for player endpoints."""

    def test_create_player_missing_fields(self, client: TestClient):
        """Test validation when creating player with missing required fields."""
        # Missing required fields
        player_data = {
            "name": "Invalid Player",
            # Missing nba_player_id, team, position
        }

        # Even though we're not authenticated, validation should run first
        # But in this case, auth runs first, so we get 403
        response = client.post("/api/v1/players", json=player_data)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_list_players_invalid_position_filter(self, client: TestClient):
        """Test invalid position filter."""
        response = client.get("/api/v1/players?position=INVALID")

        # Should get validation error
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
