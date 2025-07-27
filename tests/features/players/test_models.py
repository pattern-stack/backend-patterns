"""Tests for Player model following TDD principles."""

from datetime import date

import pytest

from app.features.players.models import Player


@pytest.mark.unit
class TestPlayerModel:
    """Test cases for the Player model structure and behavior."""

    def test_player_model_structure(self):
        """Verify all required fields exist on the Player model."""
        player = Player()

        # Basic fields
        assert hasattr(player, "id")
        assert hasattr(player, "nba_player_id")
        assert hasattr(player, "name")
        assert hasattr(player, "positions")
        assert hasattr(player, "team")
        assert hasattr(player, "jersey_number")
        assert hasattr(player, "height_inches")
        assert hasattr(player, "weight_pounds")
        assert hasattr(player, "birth_date")
        assert hasattr(player, "is_active")

        # Timestamp fields
        assert hasattr(player, "created_at")
        assert hasattr(player, "updated_at")

    def test_player_nba_integration_fields(self):
        """NBA player ID should be unique and properly indexed."""
        player = Player(nba_player_id=123456)

        # Check nba_player_id is an integer field
        assert isinstance(player.nba_player_id, int)

        # The model should have unique constraint on nba_player_id
        # This will be tested in integration tests with actual DB

    def test_player_positions_json(self):
        """Positions should be stored as JSON array with validation."""
        player = Player(positions=["PG", "SG"])

        # Positions should be a list
        assert isinstance(player.positions, list)
        assert player.positions == ["PG", "SG"]

        # Should allow empty positions
        player2 = Player(positions=[])
        assert player2.positions == []

    def test_player_team_relationship(self):
        """Team should be a string-based reference (no FK)."""
        player = Player(team="LAL")

        # Team should be a simple string field
        assert isinstance(player.team, str)
        assert player.team == "LAL"

        # Should allow null team (free agents)
        player2 = Player(team=None)
        assert player2.team is None

    def test_player_active_status(self):
        """Player should have active status with default True for soft delete."""
        # Default should be active
        player = Player()
        assert player.is_active is True

        # Should be able to set to False for soft delete
        player.is_active = False
        assert player.is_active is False

    def test_player_timestamps(self):
        """Player should have created/updated timestamp behavior."""
        player = Player()

        # Timestamps should exist but be None before persistence
        assert hasattr(player, "created_at")
        assert hasattr(player, "updated_at")

        # Timestamps will be set by the database on save
        # This will be tested in integration tests

    def test_player_table_name(self):
        """Verify correct table naming convention."""
        assert Player.__tablename__ == "players"

    def test_player_repr(self):
        """Player should have a useful string representation."""
        player = Player(name="LeBron James", team="LAL")
        assert "LeBron James" in str(player)
        assert "LAL" in str(player)

    def test_player_physical_attributes(self):
        """Test height and weight fields."""
        player = Player(
            name="Kevin Durant",
            height_inches=82,  # 6'10"
            weight_pounds=240,
        )

        assert player.height_inches == 82
        assert player.weight_pounds == 240

        # Should allow null values
        player2 = Player(name="Test Player")
        assert player2.height_inches is None
        assert player2.weight_pounds is None

    def test_player_jersey_number(self):
        """Test jersey number field."""
        player = Player(jersey_number=23)
        assert player.jersey_number == 23

        # Should allow null (unsigned players)
        player2 = Player()
        assert player2.jersey_number is None

    def test_player_birth_date(self):
        """Test birth date field."""
        birth_date = date(1984, 12, 30)
        player = Player(birth_date=birth_date)
        assert player.birth_date == birth_date

        # Should allow null
        player2 = Player()
        assert player2.birth_date is None
