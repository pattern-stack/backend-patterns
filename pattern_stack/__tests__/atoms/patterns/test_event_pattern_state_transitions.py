"""Test suite for EventPattern state transition event functionality.

This module tests automatic state transition event emission when patterns
change state, including event structure, user context capture, and configuration.
"""

from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pytest

from pattern_stack.__tests__.atoms.patterns.test_models import (
    MinimalPattern,
    RentalPattern,
)
from pattern_stack.atoms.patterns.context import ContextManager
from pattern_stack.atoms.patterns.event import InvalidStateTransitionError
from pattern_stack.atoms.shared.events import EventCategory

# Test patterns will be created using factories with test_registry fixture


class TestStateTransitionEvents:
    """Test cases for automatic state transition event emission."""

    @pytest.mark.asyncio
    async def test_state_transition_emits_state_event(self, db, mock_event_store: Mock):
        """When transition_to() is called, an event with category STATE should be emitted."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("100.00"),
        )
        await rental.ensure_reference_number(db)

        db.add(rental)
        await db.commit()

        # Perform state transition
        rental.transition_to("confirmed")
        await db.commit()

        # Verify event was emitted with correct structure
        mock_event_store.emit.assert_called()

        # Find the STATE event (there may be CHANGE events too from BasePattern)
        state_events = [
            call[0][0]
            for call in mock_event_store.emit.call_args_list
            if call[0][0].event_category == EventCategory.STATE
        ]

        assert len(state_events) > 0, "No STATE events were emitted"
        event_data = state_events[0]

        assert event_data.event_category == EventCategory.STATE
        assert event_data.event_type == "rental.state_changed"
        assert event_data.entity_type == "RentalPattern"
        assert event_data.entity_id == rental.id
        assert event_data.state_from == "requested"
        assert event_data.state_to == "confirmed"
        assert event_data.metadata["allowed_next"] == ["checked_in", "cancelled"]
        assert event_data.metadata["reference_number"] == rental.reference_number

    @pytest.mark.asyncio
    async def test_state_event_includes_user_context(self, db, mock_event_store: Mock):
        """State events should capture the current user from context."""
        test_user_id = uuid4()

        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("100.00"),
        )
        await rental.ensure_reference_number(db)

        db.add(rental)
        await db.commit()

        # Set user context and transition
        with ContextManager(user_id=test_user_id):
            rental.transition_to("confirmed")
            await db.commit()

        # Verify user ID captured
        event_data = mock_event_store.emit.call_args[0][0]
        assert event_data.user_id == test_user_id

    @pytest.mark.asyncio
    async def test_emit_state_transitions_flag_controls_emission(
        self, db, mock_event_store: Mock
    ):
        """When Pattern.emit_state_transitions=False, no state events emitted."""

        # Use MinimalPattern and modify its configuration
        MinimalPattern.Pattern.states = {"draft": ["published"], "published": []}
        MinimalPattern.Pattern.initial_state = "draft"
        MinimalPattern.Pattern.emit_state_transitions = False  # Disable state events

        pattern = MinimalPattern(value="test")
        await pattern.ensure_reference_number(db)
        pattern.state = "draft"  # Set initial state manually
        await pattern.ensure_reference_number(db)

        db.add(pattern)
        await db.commit()

        # Transition should work but not emit event
        pattern.transition_to("published")
        await db.commit()

        # Verify no state event emitted (only change tracking events)
        state_events = [
            call
            for call in mock_event_store.emit.call_args_list
            if call[0][0].event_category == EventCategory.STATE
        ]
        assert len(state_events) == 0

    @pytest.mark.asyncio
    async def test_state_event_includes_reference_number(
        self, db, mock_event_store: Mock
    ):
        """State events should include entity's reference_number in metadata."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("100.00"),
        )
        await rental.ensure_reference_number(db)

        db.add(rental)
        await db.commit()

        rental.transition_to("confirmed")
        await db.commit()

        # Find the STATE event
        state_events = [
            call[0][0]
            for call in mock_event_store.emit.call_args_list
            if call[0][0].event_category == EventCategory.STATE
        ]
        assert len(state_events) > 0
        event_data = state_events[0]

        assert event_data.metadata["reference_number"] == rental.reference_number
        assert rental.reference_number.startswith("RNT-")

    @pytest.mark.asyncio
    async def test_invalid_transition_emits_no_event(self, db, mock_event_store: Mock):
        """Failed transitions should not emit events."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("100.00"),
        )
        await rental.ensure_reference_number(db)

        db.add(rental)
        await db.commit()

        initial_call_count = mock_event_store.emit.call_count

        # Attempt invalid transition
        with pytest.raises(InvalidStateTransitionError):
            rental.transition_to("checked_out")  # Can't go directly to checked_out

        # No new events should be emitted
        assert mock_event_store.emit.call_count == initial_call_count
