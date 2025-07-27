"""Final tests to achieve 90%+ coverage for organisms layer.

This module adds the last few tests needed to reach the coverage goal.
"""

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.atoms.api.responses import PaginatedResponse
from app.features.users.models import User
from app.molecules.auth.dependencies import MockUser, UserRole
from app.molecules.players.player_api import player_api
from app.organisms.api.deps import get_current_user
from main import app

pytestmark = pytest.mark.integration


class TestListPlayersPaginationTyping:
    """Test the type narrowing case in list_players."""

    def test_list_players_returns_paginated_response(self, client: TestClient, monkeypatch):
        """Test that list_players properly handles PaginatedResponse."""

        # Create a mock PaginatedResponse
        mock_response = PaginatedResponse(
            items=[{"id": 1, "name": "Test Player", "team": "LAL"}],
            total=1,
            page=1,
            page_size=20
        )

        async def mock_search_players(*args, **kwargs):
            return mock_response

        monkeypatch.setattr(player_api, "search_players", mock_search_players)

        response = client.get("/api/v1/players")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["name"] == "Test Player"


class TestExceptionCasesCoverage:
    """Test remaining exception cases for full coverage."""

    def test_import_decode_error(self, client: TestClient):
        """Test handling of file decode errors in import."""
        admin_user = MockUser(
            User(id=1, email="admin@test.com", username="admin", hashed_password="test", is_active=True),
            role=UserRole.ADMIN
        )

        async def mock_get_current_user(*args):
            return admin_user

        app.dependency_overrides[get_current_user] = mock_get_current_user

        try:
            # Send binary data that can't be decoded as UTF-8
            files = {"file": ("players.csv", b"\xff\xfe\xfd", "text/csv")}
            response = client.post("/api/v1/players/import", files=files)

            # This should trigger a decode error which gets caught as generic exception
            assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        finally:
            app.dependency_overrides.clear()

    def test_file_read_simulation(self, client: TestClient, monkeypatch):
        """Test file read operation in import."""
        admin_user = MockUser(
            User(id=1, email="admin@test.com", username="admin", hashed_password="test", is_active=True),
            role=UserRole.ADMIN
        )

        async def mock_get_current_user(*args):
            return admin_user

        app.dependency_overrides[get_current_user] = mock_get_current_user

        # Mock the import workflow to return success
        from app.molecules.players import import_workflow

        async def mock_import_from_csv(*args, **kwargs):
            return {
                "total_rows": 2,
                "successful": 2,
                "failed": 0,
                "errors": []
            }

        monkeypatch.setattr(import_workflow.player_import_workflow, "import_from_csv", mock_import_from_csv)

        try:
            # Valid CSV content
            csv_content = "name,nba_player_id,team,positions\nPlayer 1,1001,LAL,PG\nPlayer 2,1002,BOS,SG"
            files = {"file": ("players.csv", csv_content.encode(), "text/csv")}
            response = client.post("/api/v1/players/import", files=files)

            assert response.status_code == status.HTTP_202_ACCEPTED
            data = response.json()
            assert data["status"] == "accepted"
            assert data["summary"]["successful"] == 2
        finally:
            app.dependency_overrides.clear()
