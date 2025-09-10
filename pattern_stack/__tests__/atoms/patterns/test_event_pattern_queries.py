"""Test suite for EventPattern event query functionality.

This module tests querying and retrieving events via get_events(),
get_state_history(), get_business_events(), and get_timeline() methods.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pytest

from pattern_stack.__tests__.atoms.patterns.test_models import RentalPattern
from pattern_stack.atoms.shared.events import EventCategory

# Test patterns will be created using factories with test_registry fixture


class TestEventQueries:
    """Test cases for querying emitted events."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="BE-75: Needs update for unified EventSystem")
    async def test_get_events_returns_all_event_types(self, db, mock_event_store: Mock):
        """get_events() returns changes, state, and business events."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("150.00"),
        )
        await rental.ensure_reference_number(db)

        db.add(rental)
        await db.commit()

        # Generate different event types
        rental.total_price = Decimal("175.00")  # Change event
        await db.commit()

        rental.transition_to("confirmed")  # State event
        await db.commit()

        await rental.emit_event("rental.payment_authorized", {})  # Business event

        # Query all events
        events = await rental.get_events()

        # Should have events from all categories
        categories = {event.event_category for event in events}
        assert EventCategory.CHANGE in categories
        assert EventCategory.STATE in categories
        assert EventCategory.BUSINESS in categories

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="BE-75: Needs update for unified EventSystem")
    async def test_get_state_history_filters_state_events(
        self, db, mock_event_store: Mock
    ):
        """get_state_history() returns only STATE category events."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("200.00"),
        )
        await rental.ensure_reference_number(db)

        db.add(rental)
        await db.commit()

        # Mix of events
        rental.total_price = Decimal("250.00")  # Change event
        await db.commit()

        rental.transition_to("confirmed")  # State event
        await db.commit()

        rental.transition_to("checked_in")  # Another state event
        await db.commit()

        await rental.emit_event("rental.payment_authorized", {})  # Business event

        # Get only state history
        state_history = await rental.get_state_history()

        # Should only have state events
        assert len(state_history) == 2
        assert all(
            event.event_category == EventCategory.STATE for event in state_history
        )
        assert state_history[0].state_to == "confirmed"
        assert state_history[1].state_to == "checked_in"

    @pytest.mark.asyncio
    async def test_get_business_events_filters_by_type(
        self, db, mock_event_store: Mock
    ):
        """get_business_events() returns only matching event types."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("300.00"),
        )
        await rental.ensure_reference_number(db)

        db.add(rental)
        await db.commit()

        # Emit various business events
        await rental.emit_event("rental.payment_authorized", {"amount": 300})
        await rental.emit_event("rental.check_in_complete", {"time": "14:00"})
        await rental.emit_event("rental.damage_reported", {"item": "lamp"})
        await rental.emit_event(
            "rental.payment_authorized", {"amount": 50}
        )  # Second payment

        # Filter for payment events only
        payment_events = await rental.get_business_events(["rental.payment_authorized"])

        assert len(payment_events) == 2
        assert all(e.event_type == "rental.payment_authorized" for e in payment_events)

    @pytest.mark.asyncio
    async def test_get_timeline_combines_all_sources(self, db, mock_event_store: Mock):
        """get_timeline() merges change tracking + state + business events."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("400.00"),
        )
        await rental.ensure_reference_number(db)

        db.add(rental)
        await db.commit()

        # Create comprehensive activity
        rental.total_price = Decimal("450.00")
        await db.commit()

        rental.transition_to("confirmed")
        await db.commit()

        await rental.emit_event("rental.payment_authorized", {"amount": 450})

        rental.transition_to("checked_in")
        await db.commit()

        # Get complete timeline
        timeline = await rental.get_timeline()

        # Should be chronologically ordered with all event types
        assert len(timeline) >= 4
        # Verify chronological order
        for i in range(1, len(timeline)):
            assert timeline[i].timestamp >= timeline[i - 1].timestamp

    @pytest.mark.asyncio
    async def test_get_events_with_date_filter(self, db, mock_event_store: Mock):
        """get_events() respects from_date/to_date parameters."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("500.00"),
        )
        await rental.ensure_reference_number(db)

        db.add(rental)
        await db.commit()

        now = datetime.now(UTC)
        yesterday = now - timedelta(days=1)
        tomorrow = now + timedelta(days=1)

        # Create events (mocking different timestamps would require more setup)
        await rental.emit_event("rental.payment_authorized", {})

        # Query with date range
        events = await rental.get_events(from_date=yesterday, to_date=tomorrow)

        # All events should be within range
        for event in events:
            assert yesterday <= event.timestamp <= tomorrow
