"""Tests for PlayerAPI pagination functionality."""

from datetime import UTC, datetime

import pytest

from app.atoms.api.pagination import PaginationParams
from app.atoms.api.responses import PaginatedResponse
from app.features.players.schemas.input import PlayerFilter
from app.features.users.models import User
from app.molecules.auth.dependencies import MockUser, UserRole
from app.molecules.players.player_api import PlayerAPI
from tests.features.players.factories import PlayerFactory

pytestmark = pytest.mark.unit


@pytest.fixture
def player_api_instance():
    """Create PlayerAPI instance."""
    return PlayerAPI()


@pytest.fixture
def mock_users():
    """Create mock users with different roles."""
    base_user = User(
        id=1,
        email="user@example.com",
        username="user",
        hashed_password="hash",
        is_active=True,
    )

    return {
        "guest": MockUser(base_user, role=UserRole.GUEST),
        "user": MockUser(base_user, role=UserRole.USER),
        "manager": MockUser(base_user, role=UserRole.MANAGER),
        "admin": MockUser(base_user, role=UserRole.ADMIN),
    }


@pytest.fixture
async def players_in_db(async_session):
    """Create multiple players for pagination testing."""
    players = []
    for i in range(25):  # Create 25 players
        player = PlayerFactory.build(
            name=f"Player {i:02d}",
            team="LAL" if i % 2 == 0 else "BOS",
        )
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        async_session.add(player)
        players.append(player)

    await async_session.commit()
    return players


class TestPlayerAPIPagination:
    """Test pagination functionality in PlayerAPI."""

    @pytest.mark.asyncio
    async def test_search_players_with_pagination(
        self, async_session, player_api_instance, players_in_db, mock_users
    ):
        """Test searching players returns paginated response."""
        filters = PlayerFilter()
        pagination = PaginationParams(page=1, page_size=10)

        result = await player_api_instance.search_players(
            async_session, filters, mock_users["user"], pagination
        )

        # Check it returns PaginatedResponse
        assert isinstance(result, PaginatedResponse)
        assert len(result.items) == 10
        assert result.total == 25
        assert result.page == 1
        assert result.page_size == 10
        assert result.total_pages == 3
        assert result.has_next
        assert not result.has_prev

    @pytest.mark.asyncio
    async def test_search_players_second_page(
        self, async_session, player_api_instance, players_in_db, mock_users
    ):
        """Test pagination on second page."""
        filters = PlayerFilter()
        pagination = PaginationParams(page=2, page_size=10)

        result = await player_api_instance.search_players(
            async_session, filters, mock_users["user"], pagination
        )

        assert len(result.items) == 10
        assert result.page == 2
        assert result.has_next
        assert result.has_prev

    @pytest.mark.asyncio
    async def test_search_players_last_page(
        self, async_session, player_api_instance, players_in_db, mock_users
    ):
        """Test pagination on last page with partial results."""
        filters = PlayerFilter()
        pagination = PaginationParams(page=3, page_size=10)

        result = await player_api_instance.search_players(
            async_session, filters, mock_users["user"], pagination
        )

        assert len(result.items) == 5  # 25 total, pages 1-2 have 20
        assert result.page == 3
        assert not result.has_next
        assert result.has_prev

    @pytest.mark.asyncio
    async def test_search_players_with_filter_and_pagination(
        self, async_session, player_api_instance, players_in_db, mock_users
    ):
        """Test pagination with filters applied."""
        # Filter for LAL team (should be 13 players: 0,2,4,6,8,10,12,14,16,18,20,22,24)
        filters = PlayerFilter(team="LAL")
        pagination = PaginationParams(page=1, page_size=5)

        result = await player_api_instance.search_players(
            async_session, filters, mock_users["user"], pagination
        )

        assert len(result.items) == 5
        assert result.total == 13
        assert result.total_pages == 3
        assert all(player["team"] == "LAL" for player in result.items)

    @pytest.mark.asyncio
    async def test_search_players_without_pagination(
        self, async_session, player_api_instance, players_in_db, mock_users
    ):
        """Test search without pagination returns list."""
        filters = PlayerFilter(limit=100)  # High limit to get all

        result = await player_api_instance.search_players(
            async_session, filters, mock_users["user"], pagination=None
        )

        # Should return list, not PaginatedResponse
        assert isinstance(result, list)
        assert len(result) == 25

    @pytest.mark.asyncio
    async def test_search_players_field_filtering_with_pagination(
        self, async_session, player_api_instance, players_in_db, mock_users
    ):
        """Test that field filtering works with pagination."""
        filters = PlayerFilter()
        pagination = PaginationParams(page=1, page_size=5)

        # Test as guest - should have limited fields
        result = await player_api_instance.search_players(
            async_session, filters, mock_users["guest"], pagination
        )

        assert len(result.items) == 5
        # Check guest only sees allowed fields
        for player in result.items:
            assert "created_at" not in player
            assert "updated_at" not in player
            assert "name" in player
            assert "team" in player

    @pytest.mark.asyncio
    async def test_search_players_empty_results_pagination(
        self, async_session, player_api_instance, mock_users
    ):
        """Test pagination with no results."""
        filters = PlayerFilter(team="NYK")  # No players from NYK
        pagination = PaginationParams(page=1, page_size=10)

        result = await player_api_instance.search_players(
            async_session, filters, mock_users["user"], pagination
        )

        assert len(result.items) == 0
        assert result.total == 0
        assert result.total_pages == 0
        assert not result.has_next
        assert not result.has_prev
