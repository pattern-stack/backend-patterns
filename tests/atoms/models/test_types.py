"""Tests for type definitions."""

from uuid import UUID, uuid4

import pytest

from pattern_stack.atoms.models.types import (
    ContestId,
    EntryId,
    EventId,
    GameId,
    LeagueId,
    NBAGameId,
    NBAPlayerId,
    NBATeamId,
    PlayerId,
    RosterId,
    RosterSlotId,
    SeasonId,
    StatId,
    TeamId,
    TransactionId,
    UserId,
)


@pytest.mark.unit
class TestUUIDTypes:
    """Test UUID-based NewType definitions."""

    def test_user_id_type(self):
        """Test UserId type definition."""
        # Create a UserId
        test_uuid = uuid4()
        user_id = UserId(test_uuid)

        # Verify it's a UUID
        assert isinstance(user_id, UUID)
        assert user_id == test_uuid

    def test_player_id_type(self):
        """Test PlayerId type definition."""
        test_uuid = uuid4()
        player_id = PlayerId(test_uuid)

        assert isinstance(player_id, UUID)
        assert player_id == test_uuid

    def test_team_id_type(self):
        """Test TeamId type definition."""
        test_uuid = uuid4()
        team_id = TeamId(test_uuid)

        assert isinstance(team_id, UUID)
        assert team_id == test_uuid

    def test_league_id_type(self):
        """Test LeagueId type definition."""
        test_uuid = uuid4()
        league_id = LeagueId(test_uuid)

        assert isinstance(league_id, UUID)
        assert league_id == test_uuid

    def test_game_id_type(self):
        """Test GameId type definition."""
        test_uuid = uuid4()
        game_id = GameId(test_uuid)

        assert isinstance(game_id, UUID)
        assert game_id == test_uuid

    def test_roster_slot_id_type(self):
        """Test RosterSlotId type definition."""
        test_uuid = uuid4()
        roster_slot_id = RosterSlotId(test_uuid)

        assert isinstance(roster_slot_id, UUID)
        assert roster_slot_id == test_uuid

    def test_season_id_type(self):
        """Test SeasonId type definition."""
        test_uuid = uuid4()
        season_id = SeasonId(test_uuid)

        assert isinstance(season_id, UUID)
        assert season_id == test_uuid

    def test_contest_id_type(self):
        """Test ContestId type definition."""
        test_uuid = uuid4()
        contest_id = ContestId(test_uuid)

        assert isinstance(contest_id, UUID)
        assert contest_id == test_uuid

    def test_entry_id_type(self):
        """Test EntryId type definition."""
        test_uuid = uuid4()
        entry_id = EntryId(test_uuid)

        assert isinstance(entry_id, UUID)
        assert entry_id == test_uuid

    def test_roster_id_type(self):
        """Test RosterId type definition."""
        test_uuid = uuid4()
        roster_id = RosterId(test_uuid)

        assert isinstance(roster_id, UUID)
        assert roster_id == test_uuid

    def test_transaction_id_type(self):
        """Test TransactionId type definition."""
        test_uuid = uuid4()
        transaction_id = TransactionId(test_uuid)

        assert isinstance(transaction_id, UUID)
        assert transaction_id == test_uuid

    def test_event_id_type(self):
        """Test EventId type definition."""
        test_uuid = uuid4()
        event_id = EventId(test_uuid)

        assert isinstance(event_id, UUID)
        assert event_id == test_uuid

    def test_stat_id_type(self):
        """Test StatId type definition."""
        test_uuid = uuid4()
        stat_id = StatId(test_uuid)

        assert isinstance(stat_id, UUID)
        assert stat_id == test_uuid

    def test_uuid_type_string_conversion(self):
        """Test that UUID types can be converted to strings."""
        test_uuid = uuid4()
        user_id = UserId(test_uuid)

        assert str(user_id) == str(test_uuid)
        assert user_id.hex == test_uuid.hex

    def test_uuid_type_comparison(self):
        """Test that UUID types can be compared."""
        uuid1 = uuid4()
        uuid2 = uuid4()

        user_id1 = UserId(uuid1)
        user_id2 = UserId(uuid2)
        user_id1_duplicate = UserId(uuid1)

        assert user_id1 == user_id1_duplicate
        assert user_id1 != user_id2
        assert user_id1 == uuid1  # Can compare with base UUID


@pytest.mark.unit
class TestExternalSystemTypes:
    """Test external system ID types."""

    def test_nba_player_id_type(self):
        """Test NBAPlayerId type definition."""
        # NBA player IDs are integers
        player_id = NBAPlayerId(2544)  # LeBron James

        assert isinstance(player_id, int)
        assert player_id == 2544

    def test_nba_game_id_type(self):
        """Test NBAGameId type definition."""
        # NBA game IDs are strings
        game_id = NBAGameId("0022300001")

        assert isinstance(game_id, str)
        assert game_id == "0022300001"

    def test_nba_team_id_type(self):
        """Test NBATeamId type definition."""
        # NBA team IDs are integers
        team_id = NBATeamId(1610612747)  # Lakers

        assert isinstance(team_id, int)
        assert team_id == 1610612747

    def test_external_id_arithmetic(self):
        """Test that external ID types preserve base type operations."""
        # Integer types should support arithmetic
        player_id1 = NBAPlayerId(100)
        player_id2 = NBAPlayerId(200)

        # These work at runtime (though type checkers may complain)
        assert player_id1 < player_id2
        assert player_id1 + 100 == 200

        # String types should support string operations
        game_id = NBAGameId("0022300001")
        assert game_id.startswith("002")
        assert len(game_id) == 10


@pytest.mark.unit
class TestTypeCreation:
    """Test creating type instances in various ways."""

    def test_create_from_string_uuid(self):
        """Test creating UUID types from string representations."""
        uuid_str = "550e8400-e29b-41d4-a716-446655440000"
        user_id = UserId(UUID(uuid_str))

        assert str(user_id) == uuid_str

    def test_create_from_hex_uuid(self):
        """Test creating UUID types from hex representations."""
        test_uuid = uuid4()
        hex_str = test_uuid.hex

        user_id = UserId(UUID(hex_str))
        assert user_id == test_uuid

    def test_create_external_ids_with_validation(self):
        """Test creating external IDs with basic validation."""
        # Valid NBA player ID
        player_id = NBAPlayerId(1)
        assert player_id == 1

        # Valid NBA game ID
        game_id = NBAGameId("0022300001")
        assert game_id == "0022300001"

        # Valid NBA team ID
        team_id = NBATeamId(1610612737)
        assert team_id == 1610612737


@pytest.mark.unit
class TestTypeAnnotations:
    """Test that types work correctly with type annotations."""

    def test_function_with_typed_parameters(self):
        """Test using NewTypes in function signatures."""

        def get_user_name(user_id: UserId) -> str:
            """Example function using UserId type."""
            return f"User-{user_id}"

        test_uuid = uuid4()
        user_id = UserId(test_uuid)
        result = get_user_name(user_id)

        assert result == f"User-{test_uuid}"

    def test_generic_collections_with_types(self):
        """Test using NewTypes in generic collections."""
        # List of UserIds
        user_ids: list[UserId] = []
        for _ in range(3):
            user_ids.append(UserId(uuid4()))

        assert len(user_ids) == 3
        assert all(isinstance(uid, UUID) for uid in user_ids)

        # Dict with typed keys
        user_names: dict[UserId, str] = {}
        user_id = UserId(uuid4())
        user_names[user_id] = "Test User"

        assert user_names[user_id] == "Test User"

    def test_optional_types(self):
        """Test using NewTypes with Optional."""

        def maybe_get_user(user_id: UserId | None) -> str | None:
            """Example function with optional UserId."""
            if user_id is None:
                return None
            return f"User-{user_id}"

        # Test with None
        assert maybe_get_user(None) is None

        # Test with actual UserId
        user_id = UserId(uuid4())
        assert maybe_get_user(user_id) == f"User-{user_id}"


@pytest.mark.unit
class TestTypeEdgeCases:
    """Test edge cases and special scenarios."""

    def test_type_identity(self):
        """Test that NewTypes maintain identity through operations."""
        original_uuid = uuid4()
        user_id = UserId(original_uuid)

        # Should maintain identity through string conversion and back
        uuid_from_string = UUID(str(user_id))
        assert uuid_from_string == original_uuid

    def test_type_serialization(self):
        """Test that types can be serialized and deserialized."""
        import json

        # UUID types can be serialized as strings
        user_id = UserId(uuid4())
        serialized = json.dumps(str(user_id))
        deserialized = UserId(UUID(json.loads(serialized)))

        assert deserialized == user_id

        # Integer types
        player_id = NBAPlayerId(2544)
        serialized = json.dumps(player_id)
        deserialized = NBAPlayerId(json.loads(serialized))

        assert deserialized == player_id

    def test_type_in_dataclass(self):
        """Test using NewTypes in dataclasses."""
        from dataclasses import dataclass

        @dataclass
        class UserProfile:
            user_id: UserId
            favorite_player_id: PlayerId
            favorite_team_id: TeamId

        test_profile = UserProfile(
            user_id=UserId(uuid4()),
            favorite_player_id=PlayerId(uuid4()),
            favorite_team_id=TeamId(uuid4()),
        )

        assert isinstance(test_profile.user_id, UUID)
        assert isinstance(test_profile.favorite_player_id, UUID)
        assert isinstance(test_profile.favorite_team_id, UUID)

    def test_type_inheritance_behavior(self):
        """Test that NewTypes behave correctly with inheritance."""
        # NewTypes are not true subclasses, so isinstance checks against
        # the NewType itself won't work as expected
        user_id = UserId(uuid4())

        # This works - checking against the base type
        assert isinstance(user_id, UUID)

        # Can't check isinstance against NewType itself
        # This is a known limitation of NewType

    def test_zero_and_empty_values(self):
        """Test types with zero/empty values."""
        # Zero player ID
        zero_player = NBAPlayerId(0)
        assert zero_player == 0

        # Empty string game ID (though likely invalid in practice)
        empty_game = NBAGameId("")
        assert empty_game == ""

    def test_uuid_nil_and_max(self):
        """Test special UUID values."""
        # Nil UUID (all zeros)
        nil_uuid = UUID("00000000-0000-0000-0000-000000000000")
        nil_user_id = UserId(nil_uuid)
        assert nil_user_id == nil_uuid

        # Max UUID (all ones)
        max_uuid = UUID("ffffffff-ffff-ffff-ffff-ffffffffffff")
        max_user_id = UserId(max_uuid)
        assert max_user_id == max_uuid
