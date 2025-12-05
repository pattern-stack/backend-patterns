"""Tests for phase metadata enrichment in introspection."""

from typing import ClassVar

from pattern_stack.atoms.metadata.introspection import introspect_model
from pattern_stack.atoms.patterns import EventPattern, Field
from pattern_stack.atoms.patterns.phases import StatePhase


class TestIntrospectionPhaseEnrichment:
    """Tests for _enrich_field_metadata hook in introspection."""

    def test_introspect_model_calls_enrich_hook(self):
        """introspect_model should call _enrich_field_metadata if present."""

        class Order(EventPattern):
            __tablename__ = "test_order_introspect"

            class Pattern:
                entity = "order"
                states: ClassVar = {"draft": ["done"], "done": []}
                state_phases: ClassVar = {
                    "draft": StatePhase.INITIAL,
                    "done": StatePhase.SUCCESS,
                }

            name = Field(str, required=True, ui_label="Name")

        fields = introspect_model(Order)

        state_field = next((f for f in fields if f["field"] == "state"), None)
        assert state_field is not None
        assert "format" in state_field
        assert "statusColors" in state_field["format"]
        assert state_field["format"]["statusColors"]["draft"] == "neutral"
        assert state_field["format"]["statusColors"]["done"] == "success"
