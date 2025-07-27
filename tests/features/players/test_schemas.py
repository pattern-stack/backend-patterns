"""Tests for Player schemas following TDD principles."""

from datetime import UTC, date

import pytest
from pydantic import ValidationError

from app.features.players.schemas.input import PlayerCreate, PlayerFilter, PlayerUpdate
from app.features.players.schemas.internal import PlayerInDB
from app.features.players.schemas.output import (
    PlayerReference,
    PlayerResponse,
    PlayerSummary,
)


@pytest.mark.unit
class TestPlayerCreateSchema:
    """Test cases for PlayerCreate schema validation."""

    def test_player_create_schema_valid(self):
        """Test creating a player with valid data."""
        data = {
            "nba_player_id": 123456,
            "name": "LeBron James",
            "positions": ["SF", "PF"],
            "team": "LAL",
            "jersey_number": 23,
            "height_inches": 81,
            "weight_pounds": 250,
            "birth_date": "1984-12-30",
        }
        player = PlayerCreate(**data)
        assert player.nba_player_id == 123456
        assert player.name == "LeBron James"
        assert player.positions == ["SF", "PF"]
        assert player.team == "LAL"
        assert player.jersey_number == 23

    def test_player_create_required_fields(self):
        """Test that required fields are enforced."""
        with pytest.raises(ValidationError) as exc_info:
            PlayerCreate()

        errors = exc_info.value.errors()
        error_fields = [error["loc"][0] for error in errors]
        assert "nba_player_id" in error_fields
        assert "name" in error_fields
        assert "positions" in error_fields

    def test_player_create_minimal(self):
        """Test creating a player with minimal required data."""
        data = {"nba_player_id": 123456, "name": "Test Player", "positions": ["PG"]}
        player = PlayerCreate(**data)
        assert player.team is None
        assert player.jersey_number is None
        assert player.height_inches is None
        assert player.weight_pounds is None
        assert player.birth_date is None

    def test_player_create_duplicate_positions(self):
        """Test that duplicate positions are not allowed."""
        with pytest.raises(ValidationError) as exc_info:
            PlayerCreate(
                nba_player_id=123456,
                name="Test Player",
                positions=["PG", "PG"],  # Duplicate position
            )

        errors = exc_info.value.errors()
        assert any("unique" in str(error).lower() for error in errors)


@pytest.mark.unit
class TestPlayerUpdateSchema:
    """Test cases for PlayerUpdate schema."""

    def test_player_update_all_optional(self):
        """All fields should be optional in update schema."""
        # Empty update should be valid
        update = PlayerUpdate()
        assert update.model_dump(exclude_unset=True) == {}

    def test_player_update_partial(self):
        """Test partial updates with some fields."""
        update = PlayerUpdate(team="BOS", jersey_number=0, positions=["PG", "SG"])
        assert update.team == "BOS"
        assert update.jersey_number == 0
        assert update.positions == ["PG", "SG"]

        # Other fields should not be set
        dumped = update.model_dump(exclude_unset=True)
        assert "name" not in dumped
        assert "height_inches" not in dumped

    def test_player_update_protects_immutable_fields(self):
        """NBA player ID should not be updatable."""
        update = PlayerUpdate()
        assert not hasattr(update, "nba_player_id")

        # Should raise error if trying to include nba_player_id
        with pytest.raises(ValidationError):
            PlayerUpdate(nba_player_id=123456)

    def test_player_update_duplicate_positions(self):
        """Test that duplicate positions are not allowed in updates."""
        with pytest.raises(ValidationError) as exc_info:
            PlayerUpdate(positions=["SG", "SG"])  # Duplicate position

        errors = exc_info.value.errors()
        assert any("unique" in str(error).lower() for error in errors)


@pytest.mark.unit
class TestPlayerResponseSchema:
    """Test cases for PlayerResponse schema."""

    def test_player_response_schema(self):
        """Test full player response serialization."""
        player_data = {
            "id": 1,
            "nba_player_id": 123456,
            "name": "Stephen Curry",
            "positions": ["PG"],
            "team": "GSW",
            "jersey_number": 30,
            "height_inches": 74,
            "weight_pounds": 185,
            "birth_date": date(1988, 3, 14),
            "is_active": True,
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        response = PlayerResponse(**player_data)
        assert response.id == 1
        assert response.name == "Stephen Curry"
        assert response.team == "GSW"
        assert response.is_active is True

    def test_player_response_computed_fields(self):
        """Test computed fields like display_name or age."""
        player_data = {
            "id": 1,
            "nba_player_id": 123456,
            "name": "Giannis Antetokounmpo",
            "positions": ["PF", "C"],
            "team": "MIL",
            "jersey_number": 34,
            "height_inches": 83,
            "weight_pounds": 242,
            "birth_date": date(1994, 12, 6),
            "is_active": True,
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        response = PlayerResponse(**player_data)
        # Should have a display name combining name and jersey
        assert hasattr(response, "display_name")
        assert response.display_name == "Giannis Antetokounmpo (#34)"

    def test_player_response_display_name_no_jersey(self):
        """Test display_name property when jersey_number is None."""
        player_data = {
            "id": 1,
            "nba_player_id": 123456,
            "name": "Test Player",
            "positions": ["PF"],
            "team": "LAL",
            "jersey_number": None,  # No jersey number
            "is_active": True,
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        response = PlayerResponse(**player_data)
        assert hasattr(response, "display_name")
        assert response.display_name == "Test Player"  # Just the name, no jersey


@pytest.mark.unit
class TestPlayerFilterSchema:
    """Test cases for PlayerFilter schema."""

    def test_player_filter_schema(self):
        """Test filter schema for search operations."""
        filter_data = {
            "team": "LAL",
            "positions": ["SF", "PF"],
            "is_active": True,
            "search": "LeBron",
        }
        filter_obj = PlayerFilter(**filter_data)
        assert filter_obj.team == "LAL"
        assert filter_obj.positions == ["SF", "PF"]
        assert filter_obj.is_active is True
        assert filter_obj.search == "LeBron"

    def test_player_filter_pagination(self):
        """Test pagination support in filter schema."""
        filter_obj = PlayerFilter(limit=10, offset=20)
        assert filter_obj.limit == 10
        assert filter_obj.offset == 20

        # Default values
        default_filter = PlayerFilter()
        assert default_filter.limit == 20  # Default limit
        assert default_filter.offset == 0  # Default offset


@pytest.mark.unit
class TestPositionEnumValidation:
    """Test position enum validation."""

    def test_valid_positions(self):
        """Test that only valid NBA positions are allowed."""
        valid_positions = ["PG", "SG", "SF", "PF", "C"]
        for pos in valid_positions:
            player = PlayerCreate(
                nba_player_id=123456, name="Test Player", positions=[pos]
            )
            assert pos in player.positions

    def test_invalid_position_raises_error(self):
        """Test that invalid positions raise validation error."""
        with pytest.raises(ValidationError) as exc_info:
            PlayerCreate(
                nba_player_id=123456,
                name="Test Player",
                positions=["XX"],  # Invalid position
            )

        errors = exc_info.value.errors()
        assert any("positions" in str(error) for error in errors)

    def test_multiple_positions(self):
        """Test that players can have multiple positions."""
        player = PlayerCreate(
            nba_player_id=123456,
            name="Test Player",
            positions=["SG", "SF"],  # Guard-Forward
        )
        assert len(player.positions) == 2
        assert "SG" in player.positions
        assert "SF" in player.positions


@pytest.mark.unit
class TestPlayerReferenceSchema:
    """Test minimal player reference schema."""

    def test_player_reference_minimal(self):
        """Test minimal schema for relationships."""
        ref_data = {"id": 1, "name": "Kevin Durant", "team": "PHX"}
        ref = PlayerReference(**ref_data)
        assert ref.id == 1
        assert ref.name == "Kevin Durant"
        assert ref.team == "PHX"

        # Should not include unnecessary fields
        assert not hasattr(ref, "height_inches")
        assert not hasattr(ref, "weight_pounds")


@pytest.mark.unit
class TestPlayerSummarySchema:
    """Test player summary schema for lists."""

    def test_player_summary(self):
        """Test abbreviated player info for lists."""
        summary_data = {
            "id": 1,
            "nba_player_id": 123456,
            "name": "Jayson Tatum",
            "positions": ["SF", "PF"],
            "team": "BOS",
            "jersey_number": 0,
            "is_active": True,
        }
        summary = PlayerSummary(**summary_data)
        assert summary.id == 1
        assert summary.name == "Jayson Tatum"
        assert summary.team == "BOS"
        assert summary.jersey_number == 0

        # Should not include detailed fields
        assert not hasattr(summary, "birth_date")
        assert not hasattr(summary, "height_inches")


@pytest.mark.unit
class TestPlayerInDBSchema:
    """Test cases for PlayerInDB internal schema."""

    def test_player_in_db_all_fields(self):
        """Test creating PlayerInDB with all fields populated."""
        from datetime import datetime

        player_data = {
            "id": 1,
            "nba_player_id": 123456,
            "name": "LeBron James",
            "positions": ["SF", "PF"],
            "team": "LAL",
            "jersey_number": 23,
            "height_inches": 81,
            "weight_pounds": 250,
            "birth_date": date(1984, 12, 30),
            "is_active": True,
            "created_at": datetime(2024, 1, 1, 0, 0, 0, tzinfo=UTC),
            "updated_at": datetime(2024, 1, 1, 0, 0, 0, tzinfo=UTC),
        }
        player = PlayerInDB(**player_data)

        assert player.id == 1
        assert player.nba_player_id == 123456
        assert player.name == "LeBron James"
        assert player.positions == ["SF", "PF"]
        assert player.team == "LAL"
        assert player.jersey_number == 23
        assert player.height_inches == 81
        assert player.weight_pounds == 250
        assert player.birth_date == date(1984, 12, 30)
        assert player.is_active is True
        assert isinstance(player.created_at, datetime)
        assert isinstance(player.updated_at, datetime)

    def test_player_in_db_required_fields(self):
        """Test that all required fields are enforced."""
        with pytest.raises(ValidationError) as exc_info:
            PlayerInDB()

        errors = exc_info.value.errors()
        error_fields = [error["loc"][0] for error in errors]

        # Check all required fields
        assert "id" in error_fields
        assert "nba_player_id" in error_fields
        assert "name" in error_fields
        assert "positions" in error_fields
        assert "created_at" in error_fields
        assert "updated_at" in error_fields

    def test_player_in_db_minimal(self):
        """Test creating PlayerInDB with minimal required data."""
        from datetime import datetime

        player_data = {
            "id": 1,
            "nba_player_id": 123456,
            "name": "Test Player",
            "positions": ["PG"],
            "created_at": datetime(2024, 1, 1, 0, 0, 0, tzinfo=UTC),
            "updated_at": datetime(2024, 1, 1, 0, 0, 0, tzinfo=UTC),
        }
        player = PlayerInDB(**player_data)

        # Optional fields should be None or default
        assert player.team is None
        assert player.jersey_number is None
        assert player.height_inches is None
        assert player.weight_pounds is None
        assert player.birth_date is None
        assert player.is_active is True  # Default value

    def test_player_in_db_datetime_parsing(self):
        """Test datetime field parsing from strings."""
        from datetime import datetime

        player_data = {
            "id": 1,
            "nba_player_id": 123456,
            "name": "Test Player",
            "positions": ["PG"],
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-06-15T12:30:45Z",
        }
        player = PlayerInDB(**player_data)

        assert isinstance(player.created_at, datetime)
        assert isinstance(player.updated_at, datetime)
        assert player.created_at.year == 2024
        assert player.created_at.month == 1
        assert player.updated_at.month == 6
        assert player.updated_at.hour == 12

    def test_player_in_db_date_parsing(self):
        """Test date field parsing from strings."""
        player_data = {
            "id": 1,
            "nba_player_id": 123456,
            "name": "Test Player",
            "positions": ["PG"],
            "birth_date": "1990-05-15",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
        player = PlayerInDB(**player_data)

        assert isinstance(player.birth_date, date)
        assert player.birth_date.year == 1990
        assert player.birth_date.month == 5
        assert player.birth_date.day == 15

    def test_player_in_db_position_validation(self):
        """Test position enum list validation."""
        from datetime import datetime

        # Valid positions
        player_data = {
            "id": 1,
            "nba_player_id": 123456,
            "name": "Test Player",
            "positions": ["PG", "SG", "SF"],
            "created_at": datetime.now(UTC),
            "updated_at": datetime.now(UTC),
        }
        player = PlayerInDB(**player_data)
        assert len(player.positions) == 3
        assert all(pos in ["PG", "SG", "SF", "PF", "C"] for pos in player.positions)

        # Invalid position should raise error
        player_data["positions"] = ["PG", "XX"]  # XX is invalid
        with pytest.raises(ValidationError) as exc_info:
            PlayerInDB(**player_data)

        errors = exc_info.value.errors()
        assert any("positions" in str(error) for error in errors)

    def test_player_in_db_orm_mode(self):
        """Test ORM mode configuration."""
        # The model should have from_attributes=True configured
        assert PlayerInDB.model_config.get("from_attributes") is True

    def test_player_in_db_field_types(self):
        """Test field type validation."""
        from datetime import datetime

        base_data = {
            "id": 1,
            "nba_player_id": 123456,
            "name": "Test Player",
            "positions": ["PG"],
            "created_at": datetime.now(UTC),
            "updated_at": datetime.now(UTC),
        }

        # Test integer field validation
        for field in [
            "id",
            "nba_player_id",
            "jersey_number",
            "height_inches",
            "weight_pounds",
        ]:
            if field in ["id", "nba_player_id"]:
                # Required fields
                invalid_data = base_data.copy()
                invalid_data[field] = "not_an_int"
                with pytest.raises(ValidationError):
                    PlayerInDB(**invalid_data)
            else:
                # Optional fields
                valid_data = base_data.copy()
                valid_data[field] = 42
                player = PlayerInDB(**valid_data)
                assert getattr(player, field) == 42

        # Test string field validation
        invalid_data = base_data.copy()
        invalid_data["name"] = 123  # Should be string
        with pytest.raises(ValidationError):
            PlayerInDB(**invalid_data)

        # Test boolean field validation
        invalid_data = base_data.copy()
        invalid_data["is_active"] = "not_a_bool"  # Should be boolean
        with pytest.raises(ValidationError):
            PlayerInDB(**invalid_data)

    def test_player_in_db_example_in_schema(self):
        """Test that the schema includes a proper example."""
        schema = PlayerInDB.model_json_schema()
        assert "example" in schema
        example = schema["example"]

        # Verify example has all expected fields
        assert example["id"] == 1
        assert example["nba_player_id"] == 123456
        assert example["name"] == "LeBron James"
        assert example["positions"] == ["SF", "PF"]
        assert example["team"] == "LAL"
        assert example["jersey_number"] == 23
