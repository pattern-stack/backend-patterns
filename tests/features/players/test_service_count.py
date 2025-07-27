"""Tests for PlayerService count functionality."""

from datetime import UTC, datetime

import pytest

from app.features.players.schemas.input import PlayerFilter
from app.features.players.service import PlayerService
from tests.features.players.factories import PlayerFactory

pytestmark = pytest.mark.unit


@pytest.fixture
def player_service():
    """Create PlayerService instance."""
    return PlayerService()


@pytest.fixture
async def players_for_counting(async_session):
    """Create players with various attributes for count testing."""
    players = []

    # Create LAL players
    for i in range(8):
        player = PlayerFactory.build(
            name=f"LAL Player {i}",
            team="LAL",
            positions=["PG"] if i % 2 == 0 else ["SG"],
            is_active=True,
        )
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        async_session.add(player)
        players.append(player)

    # Create BOS players
    for i in range(5):
        player = PlayerFactory.build(
            name=f"BOS Player {i}",
            team="BOS",
            positions=["PG", "SG"] if i % 2 == 0 else ["SF"],
            is_active=True,
        )
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        async_session.add(player)
        players.append(player)

    # Create inactive players
    for i in range(3):
        player = PlayerFactory.build(
            name=f"Inactive Player {i}",
            team="MIA",
            is_active=False,
        )
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        async_session.add(player)
        players.append(player)

    await async_session.commit()
    return players


class TestPlayerServiceCount:
    """Test PlayerService count functionality."""

    @pytest.mark.asyncio
    async def test_count_all_active_players(
        self, async_session, player_service, players_for_counting
    ):
        """Test counting all active players."""
        filters = PlayerFilter()
        count = await player_service.count_players(async_session, filters)

        assert count == 13  # 8 LAL + 5 BOS (inactive not counted)

    @pytest.mark.asyncio
    async def test_count_players_by_team(
        self, async_session, player_service, players_for_counting
    ):
        """Test counting players filtered by team."""
        # Count LAL players
        filters = PlayerFilter(team="LAL")
        count = await player_service.count_players(async_session, filters)
        assert count == 8

        # Count BOS players
        filters = PlayerFilter(team="BOS")
        count = await player_service.count_players(async_session, filters)
        assert count == 5

    @pytest.mark.asyncio
    async def test_count_players_by_position(
        self, async_session, player_service, players_for_counting
    ):
        """Test counting players filtered by position."""
        # Count PG players (4 LAL + 3 BOS who have PG)
        filters = PlayerFilter(positions=["PG"])
        count = await player_service.count_players(async_session, filters)
        assert count == 7

        # Count SG players
        filters = PlayerFilter(positions=["SG"])
        count = await player_service.count_players(async_session, filters)
        assert count == 7  # 4 LAL + 3 BOS who have SG

    @pytest.mark.asyncio
    async def test_count_players_by_search(
        self, async_session, player_service, players_for_counting
    ):
        """Test counting players with search filter."""
        # Search for "LAL"
        filters = PlayerFilter(search="LAL")
        count = await player_service.count_players(async_session, filters)
        assert count == 8

        # Search for "Player 1"
        filters = PlayerFilter(search="Player 1")
        count = await player_service.count_players(async_session, filters)
        assert count == 2  # LAL Player 1 and BOS Player 1

    @pytest.mark.asyncio
    async def test_count_players_combined_filters(
        self, async_session, player_service, players_for_counting
    ):
        """Test counting with multiple filters."""
        # LAL team with PG position
        filters = PlayerFilter(team="LAL", positions=["PG"])
        count = await player_service.count_players(async_session, filters)
        assert count == 4  # Half of LAL players are PG

        # Search "Player" with SG position
        filters = PlayerFilter(search="Player", positions=["SG"])
        count = await player_service.count_players(async_session, filters)
        assert count == 7

    @pytest.mark.asyncio
    async def test_count_players_no_results(
        self, async_session, player_service, players_for_counting
    ):
        """Test counting when no players match."""
        filters = PlayerFilter(team="NYK")
        count = await player_service.count_players(async_session, filters)
        assert count == 0

    @pytest.mark.asyncio
    async def test_count_players_empty_database(self, async_session, player_service):
        """Test counting with no players in database."""
        filters = PlayerFilter()
        count = await player_service.count_players(async_session, filters)
        assert count == 0
