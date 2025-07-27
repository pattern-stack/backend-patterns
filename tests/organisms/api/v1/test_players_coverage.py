"""Additional tests to ensure 90%+ coverage of organisms layer.

This module adds specific tests targeting uncovered lines in the organisms layer.
"""

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.atoms.exceptions import NotFoundError, PermissionError, ValidationError
from app.features.users.models import User
from app.molecules.auth.dependencies import MockUser, UserRole
from app.molecules.players.player_api import player_api
from app.organisms.api.deps import get_current_user
from main import app

pytestmark = pytest.mark.integration


class TestGetPlayerErrorHandling:
    """Test error handling in get_player endpoint."""

    def test_get_player_handles_not_found_error(self, client: TestClient, monkeypatch):
        """Test that NotFoundError is properly caught and converted to 404."""

        async def mock_get_player(*args, **kwargs):
            raise NotFoundError("Player not found", resource_type="Player", resource_id="999")

        monkeypatch.setattr(player_api, "get_player", mock_get_player)

        response = client.get("/api/v1/players/999")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        data = response.json()
        assert "error" in data
        assert "Player not found" in data["error"]["message"]


class TestGetPlayerByNbaIdErrorHandling:
    """Test error handling in get_player_by_nba_id endpoint."""

    def test_get_player_by_nba_id_handles_not_found_error(self, client: TestClient, monkeypatch):
        """Test that NotFoundError is properly caught in NBA ID endpoint."""

        async def mock_get_player_by_nba_id(*args, **kwargs):
            raise NotFoundError("Player not found", resource_type="Player")

        monkeypatch.setattr(player_api, "get_player_by_nba_id", mock_get_player_by_nba_id)

        response = client.get("/api/v1/players/nba/999999")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        data = response.json()
        assert "error" in data


class TestListPlayersErrorHandling:
    """Test error handling in list players endpoint."""

    def test_list_players_handles_pagination_edge_case(self, client: TestClient, monkeypatch):
        """Test when search_players returns unexpected type."""

        async def mock_search_players(*args, **kwargs):
            # Return a non-PaginatedResponse object
            return {"unexpected": "response"}

        monkeypatch.setattr(player_api, "search_players", mock_search_players)

        response = client.get("/api/v1/players")

        # This should hit the HTTPException case at line 197-200
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        data = response.json()
        assert "Unexpected response type" in data["error"]["message"]


class TestUpdatePlayerErrorHandling:
    """Test error handling in update player endpoint."""

    def test_update_player_handles_not_found_error(self, client: TestClient, monkeypatch):
        """Test that NotFoundError is properly caught in update endpoint."""
        admin_user = MockUser(
            User(id=1, email="admin@test.com", username="admin", hashed_password="test", is_active=True),
            role=UserRole.ADMIN
        )

        async def mock_get_current_user(*args):
            return admin_user

        async def mock_update_player(*args, **kwargs):
            raise NotFoundError("Player not found")

        app.dependency_overrides[get_current_user] = mock_get_current_user
        monkeypatch.setattr(player_api, "update_player", mock_update_player)

        try:
            response = client.put("/api/v1/players/999", json={"team": "LAL"})

            assert response.status_code == status.HTTP_404_NOT_FOUND
            data = response.json()
            assert "error" in data
        finally:
            app.dependency_overrides.clear()


class TestDeactivatePlayerErrorHandling:
    """Test error handling in deactivate player endpoint."""

    def test_deactivate_player_handles_not_found_error(self, client: TestClient, monkeypatch):
        """Test that NotFoundError is properly caught in delete endpoint."""
        admin_user = MockUser(
            User(id=1, email="admin@test.com", username="admin", hashed_password="test", is_active=True),
            role=UserRole.ADMIN
        )

        async def mock_get_current_user(*args):
            return admin_user

        async def mock_deactivate_player(*args, **kwargs):
            raise NotFoundError("Player not found")

        app.dependency_overrides[get_current_user] = mock_get_current_user
        monkeypatch.setattr(player_api, "deactivate_player", mock_deactivate_player)

        try:
            response = client.delete("/api/v1/players/999")

            assert response.status_code == status.HTTP_404_NOT_FOUND
            data = response.json()
            assert "error" in data
        finally:
            app.dependency_overrides.clear()


class TestBulkImportErrorHandling:
    """Test error handling in bulk import endpoint."""

    def test_bulk_import_handles_validation_error(self, client: TestClient, monkeypatch):
        """Test ValidationError handling in bulk import."""
        admin_user = MockUser(
            User(id=1, email="admin@test.com", username="admin", hashed_password="test", is_active=True),
            role=UserRole.ADMIN
        )

        async def mock_get_current_user(*args):
            return admin_user

        app.dependency_overrides[get_current_user] = mock_get_current_user

        # Import the actual workflow to mock it
        from app.molecules.players import import_workflow

        async def mock_import_from_csv(*args, **kwargs):
            raise ValidationError("Invalid CSV format")

        monkeypatch.setattr(import_workflow.player_import_workflow, "import_from_csv", mock_import_from_csv)

        try:
            files = {"file": ("players.csv", b"invalid,csv,data", "text/csv")}
            response = client.post("/api/v1/players/import", files=files)

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            data = response.json()
            assert "CSV validation error" in data["error"]["message"]
        finally:
            app.dependency_overrides.clear()

    def test_bulk_import_handles_permission_error(self, client: TestClient, monkeypatch):
        """Test PermissionError handling in bulk import (shouldn't happen but covered)."""
        admin_user = MockUser(
            User(id=1, email="admin@test.com", username="admin", hashed_password="test", is_active=True),
            role=UserRole.ADMIN
        )

        async def mock_get_current_user(*args):
            return admin_user

        app.dependency_overrides[get_current_user] = mock_get_current_user

        from app.molecules.players import import_workflow

        async def mock_import_from_csv(*args, **kwargs):
            raise PermissionError("Insufficient permissions")

        monkeypatch.setattr(import_workflow.player_import_workflow, "import_from_csv", mock_import_from_csv)

        try:
            files = {"file": ("players.csv", b"data", "text/csv")}
            response = client.post("/api/v1/players/import", files=files)

            assert response.status_code == status.HTTP_403_FORBIDDEN
            data = response.json()
            assert "Insufficient permissions" in data["error"]["message"]
        finally:
            app.dependency_overrides.clear()

    def test_bulk_import_handles_generic_exception(self, client: TestClient, monkeypatch):
        """Test generic exception handling in bulk import."""
        admin_user = MockUser(
            User(id=1, email="admin@test.com", username="admin", hashed_password="test", is_active=True),
            role=UserRole.ADMIN
        )

        async def mock_get_current_user(*args):
            return admin_user

        app.dependency_overrides[get_current_user] = mock_get_current_user

        from app.molecules.players import import_workflow

        async def mock_import_from_csv(*args, **kwargs):
            raise Exception("Unexpected error")

        monkeypatch.setattr(import_workflow.player_import_workflow, "import_from_csv", mock_import_from_csv)

        try:
            files = {"file": ("players.csv", b"data", "text/csv")}
            response = client.post("/api/v1/players/import", files=files)

            assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
            data = response.json()
            assert "Import failed: Unexpected error" in data["error"]["message"]
        finally:
            app.dependency_overrides.clear()
