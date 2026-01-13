"""Tests for auto-mapping patterns."""

import pytest

from pattern_stack.atoms.integrations.states.patterns import (
    AUTO_MAP_PATTERNS,
    auto_map_state_name,
    get_local_states,
    get_patterns_for_state,
)


class TestAutoMapPatterns:
    """Tests for AUTO_MAP_PATTERNS constant."""

    def test_has_draft_patterns(self):
        """Draft state has expected patterns."""
        assert "draft" in AUTO_MAP_PATTERNS
        draft_patterns = AUTO_MAP_PATTERNS["draft"]
        assert "backlog" in draft_patterns
        assert "todo" in draft_patterns
        assert "open" in draft_patterns
        assert "new" in draft_patterns
        assert "pending" in draft_patterns

    def test_has_active_patterns(self):
        """Active state has expected patterns."""
        assert "active" in AUTO_MAP_PATTERNS
        active_patterns = AUTO_MAP_PATTERNS["active"]
        assert "in progress" in active_patterns
        assert "doing" in active_patterns
        assert "active" in active_patterns
        assert "started" in active_patterns
        assert "wip" in active_patterns

    def test_has_in_review_patterns(self):
        """In review state has expected patterns."""
        assert "in_review" in AUTO_MAP_PATTERNS
        review_patterns = AUTO_MAP_PATTERNS["in_review"]
        assert "in review" in review_patterns
        assert "review" in review_patterns
        assert "code review" in review_patterns
        assert "qa" in review_patterns
        assert "testing" in review_patterns

    def test_has_done_patterns(self):
        """Done state has expected patterns."""
        assert "done" in AUTO_MAP_PATTERNS
        done_patterns = AUTO_MAP_PATTERNS["done"]
        assert "done" in done_patterns
        assert "completed" in done_patterns
        assert "closed" in done_patterns
        assert "resolved" in done_patterns
        assert "shipped" in done_patterns

    def test_has_cancelled_patterns(self):
        """Cancelled state has expected patterns."""
        assert "cancelled" in AUTO_MAP_PATTERNS
        cancelled_patterns = AUTO_MAP_PATTERNS["cancelled"]
        assert "cancelled" in cancelled_patterns
        assert "canceled" in cancelled_patterns  # US spelling
        assert "won't do" in cancelled_patterns
        assert "duplicate" in cancelled_patterns
        assert "invalid" in cancelled_patterns

    def test_all_patterns_lowercase(self):
        """All patterns are lowercase for case-insensitive matching."""
        for local_state, patterns in AUTO_MAP_PATTERNS.items():
            for pattern in patterns:
                assert pattern == pattern.lower(), (
                    f"Pattern '{pattern}' for state '{local_state}' should be lowercase"
                )


class TestAutoMapStateName:
    """Tests for auto_map_state_name function."""

    @pytest.mark.parametrize(
        "remote_name,expected",
        [
            # Draft states
            ("Backlog", "draft"),
            ("TODO", "draft"),
            ("Open", "draft"),
            ("New", "draft"),
            ("Pending", "draft"),
            ("unstarted", "draft"),
            ("NOT STARTED", "draft"),
            # Active states
            ("In Progress", "active"),
            ("Doing", "active"),
            ("Active", "active"),
            ("Started", "active"),
            ("WIP", "active"),
            ("in development", "active"),
            # In review states
            ("In Review", "in_review"),
            ("Code Review", "in_review"),
            ("QA", "in_review"),
            ("Testing", "in_review"),
            ("Validation", "in_review"),
            # Done states
            ("Done", "done"),
            ("Completed", "done"),
            ("Closed", "done"),
            ("Resolved", "done"),
            ("Shipped", "done"),
            ("deployed", "done"),
            # Cancelled states
            ("Cancelled", "cancelled"),
            ("Canceled", "cancelled"),
            ("Won't Do", "cancelled"),
            ("Duplicate", "cancelled"),
            ("Invalid", "cancelled"),
        ],
    )
    def test_maps_known_patterns(self, remote_name, expected):
        """Maps known patterns to correct local state."""
        assert auto_map_state_name(remote_name) == expected

    def test_case_insensitive(self):
        """Matching is case insensitive."""
        assert auto_map_state_name("IN PROGRESS") == "active"
        assert auto_map_state_name("in progress") == "active"
        assert auto_map_state_name("In Progress") == "active"
        assert auto_map_state_name("iN pRoGrEsS") == "active"

    def test_strips_whitespace(self):
        """Strips leading/trailing whitespace."""
        assert auto_map_state_name("  In Progress  ") == "active"
        assert auto_map_state_name("\tDone\n") == "done"

    def test_returns_none_for_unknown(self):
        """Returns None for unknown state names."""
        assert auto_map_state_name("Custom State") is None
        assert auto_map_state_name("My Special Status") is None
        assert auto_map_state_name("Random") is None

    def test_returns_none_for_empty(self):
        """Returns None for empty string."""
        assert auto_map_state_name("") is None
        assert auto_map_state_name("   ") is None

    def test_exact_match_required(self):
        """Pattern must be exact match (not substring)."""
        # "progress" is not a pattern, only "in progress" is
        assert auto_map_state_name("progress") is None
        # "reviewing" is not a pattern, only "in review" is
        assert auto_map_state_name("reviewing") is None


class TestGetLocalStates:
    """Tests for get_local_states function."""

    def test_returns_all_states(self):
        """Returns all local state names."""
        states = get_local_states()
        assert "draft" in states
        assert "active" in states
        assert "in_review" in states
        assert "done" in states
        assert "cancelled" in states

    def test_returns_list(self):
        """Returns a list."""
        states = get_local_states()
        assert isinstance(states, list)

    def test_matches_auto_map_patterns_keys(self):
        """Returns same states as AUTO_MAP_PATTERNS keys."""
        states = get_local_states()
        assert set(states) == set(AUTO_MAP_PATTERNS.keys())


class TestGetPatternsForState:
    """Tests for get_patterns_for_state function."""

    def test_returns_patterns_for_known_state(self):
        """Returns patterns for a known state."""
        patterns = get_patterns_for_state("active")
        assert "in progress" in patterns
        assert "doing" in patterns
        assert "started" in patterns

    def test_returns_empty_for_unknown_state(self):
        """Returns empty list for unknown state."""
        patterns = get_patterns_for_state("unknown_state")
        assert patterns == []

    def test_returns_list(self):
        """Returns a list."""
        patterns = get_patterns_for_state("done")
        assert isinstance(patterns, list)

    def test_matches_auto_map_patterns(self):
        """Returns same patterns as in AUTO_MAP_PATTERNS."""
        for state, expected in AUTO_MAP_PATTERNS.items():
            actual = get_patterns_for_state(state)
            assert actual == expected
