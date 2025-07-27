"""Tests for Player service layer following TDD principles."""

from datetime import UTC, date, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.exc import IntegrityError

from app.features.players.models import Player
from app.features.players.schemas.input import PlayerCreate, PlayerFilter, PlayerUpdate
from app.features.players.service import PlayerService


@pytest.fixture
def mock_db_session():
    """Create a mock database session."""
    session = AsyncMock()
    # SQLAlchemy's add() is synchronous, not async
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.rollback = AsyncMock()
    return session


@pytest.fixture
def player_service():
    """Create a PlayerService instance."""
    return PlayerService()


@pytest.fixture
def sample_player_data():
    """Sample player data for testing."""
    return {
        "nba_player_id": 123456,
        "name": "LeBron James",
        "positions": ["SF", "PF"],
        "team": "LAL",
        "jersey_number": 23,
        "height_inches": 81,
        "weight_pounds": 250,
        "birth_date": date(1984, 12, 30),
    }


def setup_mock_refresh(mock_db_session, player_id=1):
    """Setup mock refresh to set ID and timestamps."""

    async def mock_refresh(player):
        player.id = player_id
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)

    mock_db_session.refresh.side_effect = mock_refresh


def create_mock_player(**kwargs):
    """Create a mock player with default values."""
    defaults = {
        "id": 1,
        "nba_player_id": 123456,
        "name": "Test Player",
        "positions": ["PG"],
        "team": "LAL",
        "jersey_number": 1,
        "height_inches": 72,
        "weight_pounds": 180,
        "birth_date": date(1990, 1, 1),
        "is_active": True,
        "created_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
    }
    defaults.update(kwargs)
    return Player(**defaults)


@pytest.mark.unit
class TestPlayerServiceCreate:
    """Test player creation functionality."""

    @pytest.mark.asyncio
    async def test_create_player(
        self, player_service, mock_db_session, sample_player_data
    ):
        """Test creating a player with validation."""
        # Arrange
        create_data = PlayerCreate(**sample_player_data)
        setup_mock_refresh(mock_db_session)

        # Act
        result = await player_service.create_player(mock_db_session, create_data)

        # Assert
        assert result.name == "LeBron James"
        assert result.nba_player_id == 123456
        assert result.team == "LAL"
        mock_db_session.add.assert_called_once()
        mock_db_session.commit.assert_called_once()
        mock_db_session.refresh.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_player_duplicate_nba_id(
        self, player_service, mock_db_session, sample_player_data
    ):
        """Test that duplicate NBA ID prevents player creation."""
        # Arrange
        create_data = PlayerCreate(**sample_player_data)
        mock_db_session.commit.side_effect = IntegrityError("", "", "")

        # Act & Assert
        with pytest.raises(ValueError, match="already exists"):
            await player_service.create_player(mock_db_session, create_data)

        mock_db_session.rollback.assert_called_once()

    @pytest.mark.asyncio
    async def test_player_created_event(
        self, player_service, mock_db_session, sample_player_data
    ):
        """Test that player.created event is published."""
        # Arrange
        create_data = PlayerCreate(**sample_player_data)
        setup_mock_refresh(mock_db_session)

        with patch("app.features.players.service.get_event_bus") as mock_get_event_bus:
            mock_event_bus = AsyncMock()
            mock_get_event_bus.return_value = mock_event_bus
            # Act
            result = await player_service.create_player(mock_db_session, create_data)

            # Assert
            mock_event_bus.publish.assert_called_once()
            event_name, event_data = mock_event_bus.publish.call_args[0]
            assert event_name == "player.created"
            assert event_data["player_id"] == result.id
            assert event_data["nba_player_id"] == 123456


@pytest.mark.unit
class TestPlayerServiceRetrieve:
    """Test player retrieval functionality."""

    @pytest.mark.asyncio
    async def test_get_player_by_id(self, player_service, mock_db_session):
        """Test retrieving player by UUID."""
        # Arrange
        player_id = 1
        mock_player = create_mock_player(
            id=player_id, name="LeBron James", nba_player_id=123456, positions=["SF"]
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_player
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await player_service.get_player(mock_db_session, player_id)

        # Assert
        assert result is not None
        assert result.id == player_id
        assert result.name == "LeBron James"

    @pytest.mark.asyncio
    async def test_get_player_by_id_not_found(self, player_service, mock_db_session):
        """Test retrieving non-existent player returns None."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await player_service.get_player(mock_db_session, 999)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_get_player_by_nba_id(self, player_service, mock_db_session):
        """Test retrieving player by NBA ID."""
        # Arrange
        nba_id = 123456
        mock_player = create_mock_player(
            id=1, name="LeBron James", nba_player_id=nba_id, positions=["SF"]
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_player
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await player_service.get_player_by_nba_id(mock_db_session, nba_id)

        # Assert
        assert result is not None
        assert result.nba_player_id == nba_id

    @pytest.mark.asyncio
    async def test_get_player_by_nba_id_not_found(
        self, player_service, mock_db_session
    ):
        """Test retrieving non-existent player by NBA ID returns None."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await player_service.get_player_by_nba_id(mock_db_session, 999999)

        # Assert
        assert result is None


@pytest.mark.unit
class TestPlayerServiceSearch:
    """Test player search functionality."""

    @pytest.mark.asyncio
    async def test_search_players(self, player_service, mock_db_session):
        """Test searching players with filters."""
        # Arrange
        filter_data = PlayerFilter(search="LeBron", team="LAL", limit=10)
        mock_players = [
            create_mock_player(
                id=1,
                name="LeBron James",
                nba_player_id=123456,
                positions=["SF"],
                team="LAL",
            )
        ]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_players
        mock_db_session.execute.return_value = mock_result

        # Act
        results = await player_service.search_players(mock_db_session, filter_data)

        # Assert
        assert len(results) == 1
        assert results[0].name == "LeBron James"
        assert results[0].team == "LAL"

    @pytest.mark.asyncio
    async def test_search_players_by_position(self, player_service, mock_db_session):
        """Test filtering players by position."""
        # Arrange
        filter_data = PlayerFilter(positions=["PG", "SG"])
        mock_players = [
            create_mock_player(
                id=1,
                name="Stephen Curry",
                nba_player_id=789,
                positions=["PG"],
                team="GSW",
            )
        ]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_players
        mock_db_session.execute.return_value = mock_result

        # Act
        results = await player_service.search_players(mock_db_session, filter_data)

        # Assert
        assert len(results) == 1
        assert "PG" in results[0].positions

    @pytest.mark.asyncio
    async def test_search_players_inactive(self, player_service, mock_db_session):
        """Test filtering players by is_active=False."""
        # Arrange
        filter_data = PlayerFilter(is_active=False)
        mock_players = [
            create_mock_player(
                id=1,
                name="Retired Player",
                nba_player_id=999,
                positions=["C"],
                team="RET",
                is_active=False,
            )
        ]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_players
        mock_db_session.execute.return_value = mock_result

        # Act
        results = await player_service.search_players(mock_db_session, filter_data)

        # Assert
        assert len(results) == 1
        assert results[0].is_active is False
        assert results[0].name == "Retired Player"


@pytest.mark.unit
class TestPlayerServiceUpdate:
    """Test player update functionality."""

    @pytest.mark.asyncio
    async def test_update_player(self, player_service, mock_db_session):
        """Test partial player updates."""
        # Arrange
        player_id = 1
        mock_player = create_mock_player(
            id=player_id,
            name="LeBron James",
            nba_player_id=123456,
            positions=["SF"],
            team="LAL",
            jersey_number=23,
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_player
        mock_db_session.execute.return_value = mock_result

        update_data = PlayerUpdate(team="MIA", jersey_number=6)

        # Act
        result = await player_service.update_player(
            mock_db_session, player_id, update_data
        )

        # Assert
        assert result.team == "MIA"
        assert result.jersey_number == 6
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_player_not_found(self, player_service, mock_db_session):
        """Test updating non-existent player raises error."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        update_data = PlayerUpdate(team="BOS")

        # Act & Assert
        with pytest.raises(ValueError, match="Player not found"):
            await player_service.update_player(mock_db_session, 999, update_data)

    @pytest.mark.asyncio
    async def test_player_updated_event(self, player_service, mock_db_session):
        """Test that player.updated event is published."""
        # Arrange
        player_id = 1
        mock_player = create_mock_player(
            id=player_id, name="LeBron James", nba_player_id=123456, positions=["SF"]
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_player
        mock_db_session.execute.return_value = mock_result

        update_data = PlayerUpdate(team="MIA")

        with patch("app.features.players.service.get_event_bus") as mock_get_event_bus:
            mock_event_bus = AsyncMock()
            mock_get_event_bus.return_value = mock_event_bus
            # Act
            await player_service.update_player(mock_db_session, player_id, update_data)

            # Assert
            mock_event_bus.publish.assert_called_once()
            event_name, event_data = mock_event_bus.publish.call_args[0]
            assert event_name == "player.updated"
            assert event_data["player_id"] == player_id


@pytest.mark.unit
class TestPlayerServiceDeactivate:
    """Test player deactivation functionality."""

    @pytest.mark.asyncio
    async def test_deactivate_player(self, player_service, mock_db_session):
        """Test soft delete functionality."""
        # Arrange
        player_id = 1
        mock_player = create_mock_player(
            id=player_id,
            name="Test Player",
            nba_player_id=123,
            positions=["PG"],
            is_active=True,
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_player
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await player_service.deactivate_player(mock_db_session, player_id)

        # Assert
        assert result.is_active is False
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_player_deactivated_event(self, player_service, mock_db_session):
        """Test that player.deactivated event is published."""
        # Arrange
        player_id = 1
        mock_player = create_mock_player(
            id=player_id,
            name="Test Player",
            nba_player_id=123,
            positions=["PG"],
            is_active=True,
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_player
        mock_db_session.execute.return_value = mock_result

        with patch("app.features.players.service.get_event_bus") as mock_get_event_bus:
            mock_event_bus = AsyncMock()
            mock_get_event_bus.return_value = mock_event_bus
            # Act
            await player_service.deactivate_player(mock_db_session, player_id)

            # Assert
            mock_event_bus.publish.assert_called_once()
            event_name, _ = mock_event_bus.publish.call_args[0]
            assert event_name == "player.deactivated"

    @pytest.mark.asyncio
    async def test_deactivate_player_not_found(self, player_service, mock_db_session):
        """Test deactivating non-existent player raises error."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Player not found"):
            await player_service.deactivate_player(mock_db_session, 999)


@pytest.mark.unit
class TestPlayerServiceBulkImport:
    """Test bulk import functionality."""

    @pytest.mark.asyncio
    async def test_bulk_import_players(self, player_service, mock_db_session):
        """Test batch import with transaction."""
        # Arrange
        players_data = [
            PlayerCreate(nba_player_id=1, name="Player 1", positions=["PG"]),
            PlayerCreate(nba_player_id=2, name="Player 2", positions=["SG"]),
            PlayerCreate(nba_player_id=3, name="Player 3", positions=["SF"]),
        ]

        # Mock refresh to set IDs and timestamps
        player_id_counter = 0

        async def mock_refresh(player):
            nonlocal player_id_counter
            player_id_counter += 1
            player.id = player_id_counter
            player.created_at = datetime.now(UTC)
            player.updated_at = datetime.now(UTC)

        mock_db_session.refresh.side_effect = mock_refresh

        # Act
        results = await player_service.bulk_import_players(
            mock_db_session, players_data
        )

        # Assert
        assert len(results) == 3
        assert mock_db_session.add.call_count == 3
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_bulk_import_rollback_on_error(self, player_service, mock_db_session):
        """Test that bulk import rolls back on error."""
        # Arrange
        players_data = [
            PlayerCreate(nba_player_id=1, name="Player 1", positions=["PG"]),
            PlayerCreate(nba_player_id=2, name="Player 2", positions=["SG"]),
        ]

        # Make the second add fail
        mock_db_session.add.side_effect = [None, IntegrityError("", "", "")]

        # Act & Assert
        with pytest.raises(ValueError, match="Bulk import failed"):
            await player_service.bulk_import_players(mock_db_session, players_data)

        mock_db_session.rollback.assert_called_once()

    @pytest.mark.asyncio
    async def test_bulk_import_players_with_events(
        self, player_service, mock_db_session
    ):
        """Test batch import publishes events for each player."""
        # Arrange
        players_data = [
            PlayerCreate(nba_player_id=1, name="Player 1", positions=["PG"]),
            PlayerCreate(nba_player_id=2, name="Player 2", positions=["SG"]),
        ]

        # Mock refresh to set IDs and timestamps
        player_id_counter = 0

        async def mock_refresh(player):
            nonlocal player_id_counter
            player_id_counter += 1
            player.id = player_id_counter
            player.created_at = datetime.now(UTC)
            player.updated_at = datetime.now(UTC)

        mock_db_session.refresh.side_effect = mock_refresh

        with patch("app.features.players.service.get_event_bus") as mock_get_event_bus:
            mock_event_bus = AsyncMock()
            mock_get_event_bus.return_value = mock_event_bus

            # Act
            results = await player_service.bulk_import_players(
                mock_db_session, players_data
            )

            # Assert
            assert len(results) == 2
            assert mock_event_bus.publish.call_count == 2

            # Check first event
            first_call = mock_event_bus.publish.call_args_list[0]
            assert first_call[0][0] == "player.created"
            assert first_call[0][1]["nba_player_id"] == 1
            assert first_call[0][1]["name"] == "Player 1"
            assert first_call[0][1]["bulk_import"] is True

            # Check second event
            second_call = mock_event_bus.publish.call_args_list[1]
            assert second_call[0][0] == "player.created"
            assert second_call[0][1]["nba_player_id"] == 2
            assert second_call[0][1]["name"] == "Player 2"
            assert second_call[0][1]["bulk_import"] is True
