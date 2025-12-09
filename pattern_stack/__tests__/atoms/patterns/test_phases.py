"""Tests for semantic phases."""

from typing import ClassVar

from pattern_stack.atoms.patterns import EventPattern
from pattern_stack.atoms.patterns.phases import (
    DEFAULT_PHASE,
    PHASE_LABELS,
    PHASE_STATUS_COLORS,
    StatePhase,
)


class TestStatePhase:
    """Tests for StatePhase enum."""

    def test_all_phases_have_colors(self):
        """Every phase must have a color mapping."""
        for phase in StatePhase:
            assert phase in PHASE_STATUS_COLORS

    def test_all_phases_have_labels(self):
        """Every phase must have a label."""
        for phase in StatePhase:
            assert phase in PHASE_LABELS

    def test_default_phase_is_valid(self):
        """Default phase must be a valid StatePhase."""
        assert DEFAULT_PHASE in StatePhase


class TestEventPatternPhases:
    """Tests for EventPattern phase integration."""

    def test_get_state_phase_with_mapping(self):
        """States with explicit phase mapping return correct phase."""

        class Order(EventPattern):
            __tablename__ = "test_phases_order"
            __table_args__ = {"extend_existing": True}

            class Pattern:
                entity = "order"
                states: ClassVar = {"draft": ["submitted"], "submitted": []}
                state_phases: ClassVar = {
                    "draft": StatePhase.INITIAL,
                    "submitted": StatePhase.ACTIVE,
                }

        assert Order.get_state_phase("draft") == StatePhase.INITIAL
        assert Order.get_state_phase("submitted") == StatePhase.ACTIVE

    def test_get_state_phase_unmapped_returns_default(self):
        """States without mapping return DEFAULT_PHASE."""

        class Order(EventPattern):
            __tablename__ = "test_phases_order_unmapped"
            __table_args__ = {"extend_existing": True}

            class Pattern:
                entity = "order"
                states: ClassVar = {"draft": ["submitted"], "submitted": []}
                # No state_phases defined

        assert Order.get_state_phase("draft") == DEFAULT_PHASE
        assert Order.get_state_phase("unknown") == DEFAULT_PHASE

    def test_get_state_phase_string_values(self):
        """String phase values are converted to StatePhase."""

        class Order(EventPattern):
            __tablename__ = "test_phases_order_string"
            __table_args__ = {"extend_existing": True}

            class Pattern:
                entity = "order"
                states: ClassVar = {"draft": []}
                state_phases: ClassVar = {"draft": "initial"}  # String, not enum

        assert Order.get_state_phase("draft") == StatePhase.INITIAL

    def test_enrich_field_metadata_adds_status_colors(self):
        """_enrich_field_metadata injects statusColors into state field."""

        class Order(EventPattern):
            __tablename__ = "test_phases_order_enrich"
            __table_args__ = {"extend_existing": True}

            class Pattern:
                entity = "order"
                states: ClassVar = {
                    "draft": ["submitted"],
                    "submitted": ["completed"],
                    "completed": [],
                }
                state_phases: ClassVar = {
                    "draft": StatePhase.INITIAL,
                    "submitted": StatePhase.ACTIVE,
                    "completed": StatePhase.SUCCESS,
                }

        fields = [
            {"field": "id", "type": "uuid"},
            {"field": "state", "type": "status"},
        ]

        enriched = Order._enrich_field_metadata(fields)

        state_field = next(f for f in enriched if f["field"] == "state")
        assert "format" in state_field
        assert "statusColors" in state_field["format"]
        assert state_field["format"]["statusColors"] == {
            "draft": "neutral",
            "submitted": "info",
            "completed": "success",
        }
