"""Tests for domain enumerations."""

import pytest

from pattern_stack.atoms.models.enums import (
    BasePosition,
    BaseRosterSlot,
    ContestType,
    EventType,
    GameStatus,
    SeasonType,
    TransactionType,
    UserRole,
)


@pytest.mark.unit
class TestBasePosition:
    """Test BasePosition enum functionality."""

    def test_base_position_values(self):
        """Test that BasePosition enum has expected values."""
        assert BasePosition.PG.value == "PG"
        assert BasePosition.SG.value == "SG"
        assert BasePosition.SF.value == "SF"
        assert BasePosition.PF.value == "PF"
        assert BasePosition.C.value == "C"

    def test_base_position_string_representation(self):
        """Test that BasePosition enum string representation works correctly."""
        assert str(BasePosition.PG) == "PG"
        assert str(BasePosition.SG) == "SG"
        assert str(BasePosition.SF) == "SF"
        assert str(BasePosition.PF) == "PF"
        assert str(BasePosition.C) == "C"

    def test_base_position_is_str_enum(self):
        """Test that BasePosition values are strings."""
        assert isinstance(BasePosition.PG, str)
        assert BasePosition.PG == "PG"
        assert BasePosition.SG == "SG"

    def test_base_position_all_members(self):
        """Test that all expected BasePosition members exist."""
        expected_positions = {"PG", "SG", "SF", "PF", "C"}
        actual_positions = {position.value for position in BasePosition}
        assert actual_positions == expected_positions

    def test_base_position_from_string(self):
        """Test creating BasePosition from string value."""
        assert BasePosition("PG") == BasePosition.PG
        assert BasePosition("SG") == BasePosition.SG
        assert BasePosition("SF") == BasePosition.SF
        assert BasePosition("PF") == BasePosition.PF
        assert BasePosition("C") == BasePosition.C

    def test_base_position_invalid_value(self):
        """Test that invalid position raises ValueError."""
        with pytest.raises(ValueError):
            BasePosition("QB")  # Football position, not basketball


@pytest.mark.unit
class TestBaseRosterSlot:
    """Test BaseRosterSlot enum functionality."""

    def test_base_roster_slot_single_positions(self):
        """Test single position roster slots."""
        # Single positions should match BasePosition values
        assert BaseRosterSlot.PG.value == "PG"
        assert BaseRosterSlot.SG.value == "SG"
        assert BaseRosterSlot.SF.value == "SF"
        assert BaseRosterSlot.PF.value == "PF"
        assert BaseRosterSlot.C.value == "C"

    def test_base_roster_slot_flex_positions(self):
        """Test flex position roster slots."""
        assert BaseRosterSlot.G.value == "G"
        assert BaseRosterSlot.F.value == "F"
        assert BaseRosterSlot.UTIL.value == "UTIL"
        assert BaseRosterSlot.BENCH.value == "BENCH"

    def test_base_roster_slot_string_representation(self):
        """Test that BaseRosterSlot enum string representation works correctly."""
        assert str(BaseRosterSlot.G) == "G"
        assert str(BaseRosterSlot.F) == "F"
        assert str(BaseRosterSlot.UTIL) == "UTIL"
        assert str(BaseRosterSlot.BENCH) == "BENCH"

    def test_base_roster_slot_all_members(self):
        """Test that all expected BaseRosterSlot members exist."""
        expected_slots = {"PG", "SG", "SF", "PF", "C", "G", "F", "UTIL", "BENCH"}
        actual_slots = {slot.value for slot in BaseRosterSlot}
        assert actual_slots == expected_slots

    def test_base_roster_slot_from_string(self):
        """Test creating BaseRosterSlot from string value."""
        assert BaseRosterSlot("G") == BaseRosterSlot.G
        assert BaseRosterSlot("F") == BaseRosterSlot.F
        assert BaseRosterSlot("UTIL") == BaseRosterSlot.UTIL
        assert BaseRosterSlot("BENCH") == BaseRosterSlot.BENCH


@pytest.mark.unit
class TestGameStatus:
    """Test GameStatus enum functionality."""

    def test_game_status_values(self):
        """Test that GameStatus enum has expected values."""
        assert GameStatus.SCHEDULED.value == "scheduled"
        assert GameStatus.IN_PROGRESS.value == "in_progress"
        assert GameStatus.FINAL.value == "final"
        assert GameStatus.POSTPONED.value == "postponed"

    def test_game_status_string_representation(self):
        """Test that GameStatus enum string representation works correctly."""
        assert str(GameStatus.SCHEDULED) == "scheduled"
        assert str(GameStatus.IN_PROGRESS) == "in_progress"
        assert str(GameStatus.FINAL) == "final"
        assert str(GameStatus.POSTPONED) == "postponed"

    def test_game_status_is_str_enum(self):
        """Test that GameStatus values are strings."""
        assert isinstance(GameStatus.SCHEDULED, str)
        assert GameStatus.SCHEDULED == "scheduled"
        assert GameStatus.IN_PROGRESS == "in_progress"

    def test_game_status_all_members(self):
        """Test that all expected GameStatus members exist."""
        expected_statuses = {"scheduled", "in_progress", "final", "postponed"}
        actual_statuses = {status.value for status in GameStatus}
        assert actual_statuses == expected_statuses

    def test_game_status_from_string(self):
        """Test creating GameStatus from string value."""
        assert GameStatus("scheduled") == GameStatus.SCHEDULED
        assert GameStatus("in_progress") == GameStatus.IN_PROGRESS
        assert GameStatus("final") == GameStatus.FINAL
        assert GameStatus("postponed") == GameStatus.POSTPONED


@pytest.mark.unit
class TestEventType:
    """Test EventType enum functionality."""

    def test_event_type_values(self):
        """Test that EventType enum has expected values."""
        assert EventType.SHOT_MADE.value == "shot.made"
        assert EventType.SHOT_MISSED.value == "shot.missed"
        assert EventType.REBOUND.value == "rebound"
        assert EventType.ASSIST.value == "assist"
        assert EventType.STEAL.value == "steal"
        assert EventType.BLOCK.value == "block"
        assert EventType.TURNOVER.value == "turnover"
        assert EventType.FOUL.value == "foul"

    def test_event_type_string_representation(self):
        """Test that EventType enum string representation works correctly."""
        assert str(EventType.SHOT_MADE) == "shot.made"
        assert str(EventType.SHOT_MISSED) == "shot.missed"
        assert str(EventType.REBOUND) == "rebound"
        assert str(EventType.ASSIST) == "assist"

    def test_event_type_all_members(self):
        """Test that all expected EventType members exist."""
        expected_events = {
            "shot.made",
            "shot.missed",
            "rebound",
            "assist",
            "steal",
            "block",
            "turnover",
            "foul",
        }
        actual_events = {event.value for event in EventType}
        assert actual_events == expected_events

    def test_event_type_from_string(self):
        """Test creating EventType from string value."""
        assert EventType("shot.made") == EventType.SHOT_MADE
        assert EventType("shot.missed") == EventType.SHOT_MISSED
        assert EventType("rebound") == EventType.REBOUND
        assert EventType("assist") == EventType.ASSIST


@pytest.mark.unit
class TestContestType:
    """Test ContestType enum functionality."""

    def test_contest_type_values(self):
        """Test that ContestType enum has expected values."""
        assert ContestType.DAILY.value == "daily"
        assert ContestType.WEEKLY.value == "weekly"
        assert ContestType.SEASON_LONG.value == "season_long"
        assert ContestType.TOURNAMENT.value == "tournament"

    def test_contest_type_string_representation(self):
        """Test that ContestType enum string representation works correctly."""
        assert str(ContestType.DAILY) == "daily"
        assert str(ContestType.WEEKLY) == "weekly"
        assert str(ContestType.SEASON_LONG) == "season_long"
        assert str(ContestType.TOURNAMENT) == "tournament"

    def test_contest_type_all_members(self):
        """Test that all expected ContestType members exist."""
        expected_types = {"daily", "weekly", "season_long", "tournament"}
        actual_types = {contest.value for contest in ContestType}
        assert actual_types == expected_types

    def test_contest_type_from_string(self):
        """Test creating ContestType from string value."""
        assert ContestType("daily") == ContestType.DAILY
        assert ContestType("weekly") == ContestType.WEEKLY
        assert ContestType("season_long") == ContestType.SEASON_LONG
        assert ContestType("tournament") == ContestType.TOURNAMENT


@pytest.mark.unit
class TestTransactionType:
    """Test TransactionType enum functionality."""

    def test_transaction_type_values(self):
        """Test that TransactionType enum has expected values."""
        assert TransactionType.ADD.value == "add"
        assert TransactionType.DROP.value == "drop"
        assert TransactionType.TRADE.value == "trade"
        assert TransactionType.WAIVER.value == "waiver"

    def test_transaction_type_string_representation(self):
        """Test that TransactionType enum string representation works correctly."""
        assert str(TransactionType.ADD) == "add"
        assert str(TransactionType.DROP) == "drop"
        assert str(TransactionType.TRADE) == "trade"
        assert str(TransactionType.WAIVER) == "waiver"

    def test_transaction_type_all_members(self):
        """Test that all expected TransactionType members exist."""
        expected_types = {"add", "drop", "trade", "waiver"}
        actual_types = {trans.value for trans in TransactionType}
        assert actual_types == expected_types

    def test_transaction_type_from_string(self):
        """Test creating TransactionType from string value."""
        assert TransactionType("add") == TransactionType.ADD
        assert TransactionType("drop") == TransactionType.DROP
        assert TransactionType("trade") == TransactionType.TRADE
        assert TransactionType("waiver") == TransactionType.WAIVER


@pytest.mark.unit
class TestSeasonType:
    """Test SeasonType enum functionality."""

    def test_season_type_values(self):
        """Test that SeasonType enum has expected values."""
        assert SeasonType.PRESEASON.value == "preseason"
        assert SeasonType.REGULAR.value == "regular"
        assert SeasonType.PLAYOFFS.value == "playoffs"
        assert SeasonType.SUMMER_LEAGUE.value == "summer_league"

    def test_season_type_string_representation(self):
        """Test that SeasonType enum string representation works correctly."""
        assert str(SeasonType.PRESEASON) == "preseason"
        assert str(SeasonType.REGULAR) == "regular"
        assert str(SeasonType.PLAYOFFS) == "playoffs"
        assert str(SeasonType.SUMMER_LEAGUE) == "summer_league"

    def test_season_type_all_members(self):
        """Test that all expected SeasonType members exist."""
        expected_types = {"preseason", "regular", "playoffs", "summer_league"}
        actual_types = {season.value for season in SeasonType}
        assert actual_types == expected_types

    def test_season_type_from_string(self):
        """Test creating SeasonType from string value."""
        assert SeasonType("preseason") == SeasonType.PRESEASON
        assert SeasonType("regular") == SeasonType.REGULAR
        assert SeasonType("playoffs") == SeasonType.PLAYOFFS
        assert SeasonType("summer_league") == SeasonType.SUMMER_LEAGUE


@pytest.mark.unit
class TestUserRole:
    """Test UserRole enum functionality."""

    def test_user_role_values(self):
        """Test that UserRole enum has expected values."""
        assert UserRole.PUBLIC.value == "public"
        assert UserRole.AUTHENTICATED.value == "authenticated"
        assert UserRole.PREMIUM.value == "premium"
        assert UserRole.ADMIN.value == "admin"

    def test_user_role_string_representation(self):
        """Test that UserRole enum string representation works correctly."""
        assert str(UserRole.PUBLIC) == "public"
        assert str(UserRole.AUTHENTICATED) == "authenticated"
        assert str(UserRole.PREMIUM) == "premium"
        assert str(UserRole.ADMIN) == "admin"

    def test_user_role_is_str_enum(self):
        """Test that UserRole values are strings."""
        assert isinstance(UserRole.PUBLIC, str)
        assert UserRole.PUBLIC == "public"
        assert UserRole.AUTHENTICATED == "authenticated"

    def test_user_role_all_members(self):
        """Test that all expected UserRole members exist."""
        expected_roles = {"public", "authenticated", "premium", "admin"}
        actual_roles = {role.value for role in UserRole}
        assert actual_roles == expected_roles

    def test_user_role_from_string(self):
        """Test creating UserRole from string value."""
        assert UserRole("public") == UserRole.PUBLIC
        assert UserRole("authenticated") == UserRole.AUTHENTICATED
        assert UserRole("premium") == UserRole.PREMIUM
        assert UserRole("admin") == UserRole.ADMIN

    def test_user_role_invalid_value(self):
        """Test that invalid role raises ValueError."""
        with pytest.raises(ValueError):
            UserRole("superuser")  # Invalid role

    def test_user_role_hierarchy(self):
        """Test that we can compare role hierarchy conceptually."""
        # Note: This test documents the conceptual hierarchy
        # PUBLIC < AUTHENTICATED < PREMIUM < ADMIN
        # The actual implementation of role comparison would be
        # handled in authorization logic, not in the enum itself
        roles_in_order = [
            UserRole.PUBLIC,
            UserRole.AUTHENTICATED,
            UserRole.PREMIUM,
            UserRole.ADMIN,
        ]
        assert len(roles_in_order) == 4
        assert roles_in_order[0] == UserRole.PUBLIC
        assert roles_in_order[-1] == UserRole.ADMIN


@pytest.mark.unit
class TestEnumEdgeCases:
    """Test edge cases for all enums."""

    def test_enum_comparison(self):
        """Test that enum members can be compared properly."""
        # Same enum comparison
        assert BasePosition.PG == BasePosition.PG
        assert BasePosition.PG != BasePosition.SG

        # String comparison
        assert BasePosition.PG == "PG"
        assert BasePosition.PG != "SG"

    def test_enum_hash(self):
        """Test that enum members can be used as dictionary keys."""
        position_dict = {
            BasePosition.PG: "Point Guard",
            BasePosition.SG: "Shooting Guard",
        }
        assert position_dict[BasePosition.PG] == "Point Guard"
        assert position_dict[BasePosition.SG] == "Shooting Guard"

    def test_enum_in_set(self):
        """Test that enum members can be used in sets."""
        positions = {BasePosition.PG, BasePosition.SG, BasePosition.PG}
        assert len(positions) == 2  # Duplicates removed
        assert BasePosition.PG in positions
        assert BasePosition.SG in positions

    def test_enum_membership(self):
        """Test enum membership checks."""
        assert "PG" in BasePosition.__members__.values()
        assert BasePosition.PG in BasePosition

    def test_enum_iteration(self):
        """Test iterating over enum members."""
        positions = list(BasePosition)
        assert len(positions) == 5
        assert BasePosition.PG in positions
        assert BasePosition.C in positions

    def test_case_sensitivity(self):
        """Test that enums are case sensitive."""
        with pytest.raises(ValueError):
            BasePosition("pg")  # lowercase should fail

        with pytest.raises(ValueError):
            GameStatus("SCHEDULED")  # uppercase should fail

    def test_invalid_enum_creation(self):
        """Test that creating enums with invalid values raises appropriate errors."""
        with pytest.raises(ValueError):
            BasePosition("InvalidPosition")

        with pytest.raises(ValueError):
            GameStatus("invalid_status")

        with pytest.raises(ValueError):
            EventType("invalid.event")
