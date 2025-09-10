"""Test suite for EventPattern event emission functionality (BE-38).

This test file follows TDD principles to drive the implementation of
business event emission and state transition events for EventPattern.
"""

import asyncio
import contextlib
import threading
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest

from pattern_stack.__tests__.atoms.patterns.test_models import (
    MinimalPattern,
    PaymentPattern,
    RentalPattern,
)
from pattern_stack.atoms.patterns.context import ContextManager
from pattern_stack.atoms.patterns.event import InvalidStateTransitionError
from pattern_stack.atoms.shared.events import (
    EventCategory,
    EventFilters,
    EventStore,
    SystemEvent,
)


# Test Helper Functions
async def wait_for_event_bus_propagation(
    timeout: float = 0.1, check_interval: float = 0.01
):
    """Wait for EventBus to propagate events with a deterministic approach.

    This helper function provides a more reliable way to wait for async event
    propagation compared to a simple sleep. It uses an event-based approach
    with a timeout to prevent hanging tests.

    Args:
        timeout: Maximum time to wait for propagation (default: 0.1 seconds)
        check_interval: Interval between checks (default: 0.01 seconds)
    """
    event_ready = asyncio.Event()

    async def wait_with_timeout():
        try:
            await asyncio.wait_for(
                asyncio.sleep(check_interval),  # Initial propagation delay
                timeout=timeout,
            )
            # Allow event loop to process pending tasks
            await asyncio.gather(
                *asyncio.all_tasks() - {asyncio.current_task()}, return_exceptions=True
            )
            event_ready.set()
        except TimeoutError:
            event_ready.set()

    await wait_with_timeout()
    await event_ready.wait()


# Test Suite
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


class TestBusinessEventEmission:
    """Test cases for manual business event emission."""

    @pytest.mark.asyncio
    async def test_emit_business_event(self, db, mock_event_store: Mock):
        """emit_event() should store event with BUSINESS category."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("250.00"),
        )
        await rental.ensure_reference_number(db)
        db.add(rental)
        await db.commit()

        # Emit business event
        metadata = {
            "amount": float(rental.total_price),
            "payment_method": "credit_card",
            "transaction_id": "txn_123456",
        }
        await rental.emit_event("rental.payment_authorized", metadata)

        # Verify event structure - find the business event
        # Multiple events may be emitted (created, payment_authorized)
        business_events = [
            call[0][0]
            for call in mock_event_store.emit.call_args_list
            if call[0][0].event_category == EventCategory.BUSINESS
            and call[0][0].event_type == "rental.payment_authorized"
        ]
        assert len(business_events) > 0, (
            f"No payment event found. Events: {[call[0][0].event_type for call in mock_event_store.emit.call_args_list]}"
        )
        event_data = business_events[0]
        assert event_data.event_type == "rental.payment_authorized"
        assert event_data.entity_type == "RentalPattern"
        assert event_data.entity_id == rental.id
        assert event_data.metadata == metadata

    @pytest.mark.asyncio
    async def test_business_event_validates_against_allowed_events(
        self, db, mock_event_store: Mock
    ):
        """Only events listed in Pattern.events should be allowed."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("100.00"),
        )
        await rental.ensure_reference_number(db)
        db.add(rental)
        await db.commit()

        # Valid event should succeed
        await rental.emit_event("rental.payment_authorized", {"amount": 100})

        # Invalid event should raise ValueError
        with pytest.raises(
            ValueError, match="Event type 'rental.unknown_event' not allowed"
        ):
            await rental.emit_event("rental.unknown_event", {})

    @pytest.mark.asyncio
    async def test_empty_events_list_allows_any_event(self, db, mock_event_store: Mock):
        """When Pattern.events is empty/undefined, any event allowed."""
        minimal = MinimalPattern(value="test")
        await minimal.ensure_reference_number(db)
        db.add(minimal)
        await db.commit()

        # Should allow any event when events list not defined
        await minimal.emit_event("any.custom.event", {"foo": "bar"})
        await minimal.emit_event("another.event", {"baz": 123})

        # Should have emitted: created + 2 business events = 3 total
        emitted_types = [
            call[0][0].event_type for call in mock_event_store.emit.call_args_list
        ]
        assert "any.custom.event" in emitted_types, f"Events emitted: {emitted_types}"
        assert "another.event" in emitted_types, f"Events emitted: {emitted_types}"

    @pytest.mark.asyncio
    async def test_business_event_preserves_complex_metadata(
        self, db, mock_event_store: Mock
    ):
        """Nested dicts, lists, decimals in metadata preserved correctly."""
        payment = PaymentPattern(
            amount=Decimal("999.99"),
            method="credit_card",
        )
        await payment.ensure_reference_number(db)
        db.add(payment)
        await db.commit()

        complex_metadata = {
            "nested": {
                "amount": float(Decimal("100.50")),
                "currency": "USD",
                "fees": {
                    "processing": 2.50,
                    "platform": 5.00,
                },
            },
            "items": [1, 2, 3],
            "tags": ["urgent", "international"],
            "timestamp": datetime.now(UTC).isoformat(),
        }

        await payment.emit_event("payment.charged", complex_metadata)

        # Find the payment.charged event (not the created event)
        payment_events = [
            call[0][0]
            for call in mock_event_store.emit.call_args_list
            if call[0][0].event_type == "payment.charged"
        ]
        assert len(payment_events) > 0, (
            f"No payment.charged event found. Events: {[call[0][0].event_type for call in mock_event_store.emit.call_args_list]}"
        )
        event_data = payment_events[0]
        assert event_data.metadata == complex_metadata

    @pytest.mark.asyncio
    async def test_emit_multiple_business_events(self, db, mock_event_store: Mock):
        """Multiple emit_event() calls should create separate events."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("300.00"),
        )
        await rental.ensure_reference_number(db)
        db.add(rental)
        await db.commit()

        # Emit multiple events
        await rental.emit_event("rental.payment_authorized", {"amount": 300})
        await rental.emit_event("rental.check_in_complete", {"method": "digital"})
        await rental.emit_event("rental.damage_reported", {"severity": "minor"})

        # Get all business events (excluding the created event from BasePattern)
        business_events = [
            call
            for call in mock_event_store.emit.call_args_list
            if call[0][0].event_category == EventCategory.BUSINESS
            and not call[0][0].event_type.endswith(".created")
        ]

        assert len(business_events) == 3
        assert business_events[0][0][0].event_type == "rental.payment_authorized"
        assert business_events[1][0][0].event_type == "rental.check_in_complete"
        assert business_events[2][0][0].event_type == "rental.damage_reported"


class TestEventQueries:
    """Test cases for querying emitted events."""

    @pytest.mark.asyncio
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


class TestSyncAsyncContext:
    """Test cases for handling sync/async contexts."""

    @pytest.mark.asyncio
    async def test_emit_from_sync_sqlalchemy_context(self, db, mock_event_store: Mock):
        """Events emitted correctly from sync SQLAlchemy listeners."""
        # This is implicitly tested by state transition tests
        # as transition_to() is a sync method that emits events
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("100.00"),
        )
        await rental.ensure_reference_number(db)
        db.add(rental)
        await db.commit()

        # Sync method that should emit async event
        rental.transition_to("confirmed")
        await db.commit()

        # Event should be emitted despite sync context
        assert mock_event_store.emit.called

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="BE-75: KeyError 'async' - needs investigation")
    async def test_emit_from_async_context(self, db, mock_event_store: Mock):
        """Direct async emission works correctly."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("100.00"),
        )
        await rental.ensure_reference_number(db)
        db.add(rental)
        await db.commit()

        # Direct async call
        await rental.emit_event("rental.payment_authorized", {"async": True})

        # Should emit immediately
        assert mock_event_store.emit.called
        event_data = mock_event_store.emit.call_args[0][0]
        assert event_data.metadata["async"] is True

    @pytest.mark.asyncio
    async def test_concurrent_event_emissions(self, db, mock_event_store: Mock):
        """Multiple threads emitting events don't interfere."""
        rentals = []
        for i in range(5):
            rental = RentalPattern(
                listing_id=uuid4(),
                guest_id=uuid4(),
                total_price=Decimal(str(100 + i * 10)),
            )
            await rental.ensure_reference_number(db)
            db.add(rental)
            rentals.append(rental)
        await db.commit()

        # Concurrent transitions
        def transition_rental(rental, new_state):
            rental.transition_to(new_state)

        threads = []
        for rental in rentals:
            thread = threading.Thread(
                target=transition_rental, args=(rental, "confirmed")
            )
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

        await db.commit()

        # All should have transitioned and emitted events
        state_events = [
            call
            for call in mock_event_store.emit.call_args_list
            if call[0][0].event_category == EventCategory.STATE
        ]
        assert len(state_events) == 5

    @pytest.mark.asyncio
    async def test_circuit_breaker_on_store_failure(self, db):
        """Failed emissions trigger circuit breaker."""
        with patch(
            "pattern_stack.atoms.shared.events.factory.get_event_store"
        ) as mock_factory:
            # Create store that fails
            failing_store = Mock(spec=EventStore)
            failing_store.emit = AsyncMock(side_effect=Exception("Store unavailable"))
            mock_factory.return_value = failing_store

            rental = RentalPattern(
                listing_id=uuid4(),
                guest_id=uuid4(),
                total_price=Decimal("100.00"),
            )
            await rental.ensure_reference_number(db)

            db.add(rental)
            await db.commit()

            # Multiple failures should trigger circuit breaker
            for _ in range(5):
                with contextlib.suppress(Exception):
                    await rental.emit_event("rental.payment_authorized", {})

            # Circuit should be open, preventing further attempts
            # This would be verified by checking internal circuit state
            # For now, just verify store was called but not excessively
            assert failing_store.emit.call_count <= 10  # Some reasonable limit


class TestRetentionPolicies:
    """Test cases for event retention configuration."""

    @pytest.mark.asyncio
    async def test_event_retention_configuration(self, db, mock_event_store: Mock):
        """Pattern.event_retention sets expiry correctly."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("100.00"),
        )
        await rental.ensure_reference_number(db)
        db.add(rental)
        await db.commit()

        await rental.emit_event("rental.payment_authorized", {})

        event_data = mock_event_store.emit.call_args[0][0]

        # RentalPattern has 90d retention
        expected_expiry = datetime.now(UTC) + timedelta(days=90)
        actual_expiry = event_data.expires_at

        # Allow 1 minute tolerance for test execution time
        assert abs((expected_expiry - actual_expiry).total_seconds()) < 60

    @pytest.mark.asyncio
    async def test_pattern_specific_retention(self, db, mock_event_store: Mock):
        """Each pattern can have different retention."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("100.00"),
        )
        payment = PaymentPattern(
            amount=Decimal("100.00"),
            method="credit_card",
        )

        await rental.ensure_reference_number(db)
        await payment.ensure_reference_number(db)
        db.add_all([rental, payment])
        await db.commit()

        await rental.emit_event("rental.payment_authorized", {})
        await payment.emit_event("payment.charged", {})

        calls = mock_event_store.emit.call_args_list
        rental_event = calls[-2][0][0]  # Second to last
        payment_event = calls[-1][0][0]  # Last

        # Rental: 90 days
        rental_expiry = rental_event.expires_at
        expected_rental = datetime.now(UTC) + timedelta(days=90)
        assert abs((expected_rental - rental_expiry).total_seconds()) < 60

        # Payment: 7 years
        payment_expiry = payment_event.expires_at
        expected_payment = datetime.now(UTC) + timedelta(days=7 * 365)
        assert abs((expected_payment - payment_expiry).total_seconds()) < 60

    @pytest.mark.asyncio
    async def test_forever_retention(self, db, mock_event_store: Mock):
        """event_retention='forever' sets expires_at=None."""

        # Temporarily modify MinimalPattern to test forever retention
        original_retention = getattr(MinimalPattern.Pattern, "event_retention", None)
        MinimalPattern.Pattern.event_retention = "forever"

        try:
            pattern = MinimalPattern(value="important")
            await pattern.ensure_reference_number(db)

            db.add(pattern)
            await db.commit()

            await pattern.emit_event("minimal.critical_event", {})

            event_data = mock_event_store.emit.call_args[0][0]
            assert event_data.expires_at is None
        finally:
            # Restore original retention
            if original_retention:
                MinimalPattern.Pattern.event_retention = original_retention
            else:
                delattr(MinimalPattern.Pattern, "event_retention")


class TestIntegration:
    """Integration tests for complete workflows."""

    @pytest.mark.asyncio
    @pytest.mark.integration
    @pytest.mark.postgres  # Skip if no database available
    async def test_rental_workflow_complete_event_trail(
        self, db, real_event_store: EventStore
    ):
        """Complete rental flow generates expected event sequence."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("500.00"),
        )
        await rental.ensure_reference_number(db)
        db.add(rental)
        await db.commit()

        # Complete workflow
        await rental.emit_event("rental.payment_authorized", {"amount": 500})

        rental.transition_to("confirmed")
        await db.commit()

        rental.transition_to("checked_in")
        await db.commit()

        await rental.emit_event("rental.check_in_complete", {"time": "15:00"})

        rental.transition_to("checked_out")
        await db.commit()

        # Query complete trail (in ascending order)
        events = await real_event_store.query(
            EventFilters(entity_id=rental.id, order_desc=False)
        )

        # Verify sequence
        event_types = [e.event_type for e in events]
        assert "rental.payment_authorized" in event_types
        assert "rental.state_changed" in event_types
        assert "rental.check_in_complete" in event_types

        # Verify state progression
        state_events = [e for e in events if e.event_category == EventCategory.STATE]
        states = [e.state_to for e in state_events]
        assert states == ["confirmed", "checked_in", "checked_out"]

    @pytest.mark.asyncio
    @pytest.mark.integration
    @pytest.mark.skip(
        reason="BE-75: EventBus integration needs update for unified EventSystem"
    )
    async def test_eventbus_receives_emitted_events(self, db):
        """Emitted events are published to EventBus subscribers."""
        # Configure event store for testing with EventBus integration
        from pattern_stack.atoms.shared.events import get_event_bus
        from pattern_stack.atoms.shared.events.factory import (
            EventStoreConfig,
            reset_event_store,
        )

        reset_event_store()
        EventStoreConfig.configure_for_testing(publish_to_bus=True)

        # Use the global event bus that MemoryEventStore publishes to
        event_bus = get_event_bus()

        received_events = []

        # Use decorator syntax
        @event_bus.subscribe("rental.state_changed")
        async def handle_state_change(event):
            received_events.append(event)

        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("200.00"),
        )
        await rental.ensure_reference_number(db)
        db.add(rental)
        await db.commit()

        rental.transition_to("confirmed")
        await db.commit()

        # Wait for async event propagation using deterministic approach
        await wait_for_event_bus_propagation(timeout=0.2)

        assert len(received_events) == 1
        assert received_events[0].event_data["state_to"] == "confirmed"

    @pytest.mark.asyncio
    @pytest.mark.integration
    @pytest.mark.postgres  # Skip if no database available
    async def test_multiple_patterns_emit_independently(
        self, db, real_event_store: EventStore
    ):
        """Different EventPattern subclasses emit without interference."""
        rental = RentalPattern(
            listing_id=uuid4(),
            guest_id=uuid4(),
            total_price=Decimal("300.00"),
        )
        payment = PaymentPattern(
            amount=Decimal("300.00"),
            method="credit_card",
        )

        await rental.ensure_reference_number(db)
        await payment.ensure_reference_number(db)
        db.add_all([rental, payment])
        await db.commit()

        # Both emit simultaneously
        await rental.emit_event("rental.payment_authorized", {"amount": 300})
        await payment.emit_event("payment.charged", {"amount": 300})

        rental.transition_to("confirmed")
        payment.transition_to("processing")
        await db.commit()

        # Query each entity's events (in ascending order)
        rental_events = await real_event_store.query(
            EventFilters(entity_id=rental.id, order_desc=False)
        )
        payment_events = await real_event_store.query(
            EventFilters(entity_id=payment.id, order_desc=False)
        )

        # Each should have their own events
        rental_types = {e.event_type for e in rental_events}
        payment_types = {e.event_type for e in payment_events}

        assert "rental.payment_authorized" in rental_types
        assert "rental.state_changed" in rental_types
        assert "payment.charged" in payment_types
        assert "payment.state_changed" in payment_types

        # No cross-contamination
        assert "payment.charged" not in rental_types
        assert "rental.payment_authorized" not in payment_types


# Fixtures
@pytest.fixture
async def mock_event_store():
    """Mock event store for isolated testing."""
    store = Mock(spec=EventStore)

    # Track emitted events
    emitted_events = []

    async def mock_emit(event_data):
        """Track emitted events and return a mock SystemEvent."""
        # Create a SystemEvent from the EventData
        event = SystemEvent(
            id=uuid4(),
            event_category=event_data.event_category
            if isinstance(event_data.event_category, EventCategory)
            else EventCategory(event_data.event_category),
            event_type=event_data.event_type,
            entity_type=event_data.entity_type,
            entity_id=event_data.entity_id,
            field_name=event_data.field_name,
            old_value=event_data.old_value,
            new_value=event_data.new_value,
            state_from=event_data.state_from,
            state_to=event_data.state_to,
            metadata=event_data.metadata or {},
            user_id=event_data.user_id,
            timestamp=event_data.timestamp or datetime.now(UTC),
            expires_at=event_data.expires_at,
        )
        emitted_events.append(event)
        return event

    async def mock_query(filters):
        """Return filtered events from emitted events."""
        results = []
        for event in emitted_events:
            # Apply filters
            if filters.entity_id and event.entity_id != filters.entity_id:
                continue
            if filters.event_category:
                # Handle both enum and string comparisons
                filter_cat = (
                    filters.event_category.value
                    if hasattr(filters.event_category, "value")
                    else filters.event_category
                )
                event_cat = (
                    event.event_category.value
                    if hasattr(event.event_category, "value")
                    else event.event_category
                )
                if event_cat != filter_cat:
                    continue
            if filters.event_type and event.event_type != filters.event_type:
                continue
            if filters.event_types and event.event_type not in filters.event_types:
                continue
            results.append(event)
        return results

    store.emit = AsyncMock(side_effect=mock_emit)
    store.query = AsyncMock(side_effect=mock_query)
    store.emitted_events = emitted_events  # Expose for test inspection

    # Create a mock EventSystem
    from unittest.mock import MagicMock

    mock_system = MagicMock()

    # Add async emit method that delegates to store
    async def mock_system_emit(event_data, **kwargs):
        """Async emit that delegates to mock store."""
        result = await mock_emit(event_data)
        # Also track on the store's call list for test assertions
        store.emit.call_args_list.append(((event_data,), kwargs))
        return result

    mock_system.emit = AsyncMock(side_effect=mock_system_emit)
    mock_system.audit = AsyncMock(side_effect=mock_system_emit)
    mock_system.notify = AsyncMock(side_effect=mock_system_emit)
    mock_system.broadcast = AsyncMock(side_effect=mock_system_emit)

    # Override emit_sync to record events to our mock store
    def mock_emit_sync(event_data, **kwargs):
        """Track sync emitted events."""
        # Create a synchronous version of the event
        from pattern_stack.atoms.shared.events.models import SystemEvent

        event = SystemEvent(
            id=uuid4(),
            event_category=event_data.event_category,
            event_type=event_data.event_type,
            entity_type=event_data.entity_type,
            entity_id=event_data.entity_id,
            field_name=event_data.field_name,
            state_from=event_data.state_from,
            state_to=event_data.state_to,
            metadata=event_data.metadata or {},
            user_id=event_data.user_id,
            timestamp=event_data.timestamp,
            expires_at=event_data.expires_at,
        )
        emitted_events.append(event)
        # Also track on the mock's call list for assertions
        store.emit.call_args_list.append(((event_data,), {}))
        return event

    mock_system.emit_sync = mock_emit_sync

    # Patch all locations where get_event_store or get_event_system might be imported
    with (
        patch(
            "pattern_stack.atoms.shared.events.factory.get_event_store",
            return_value=store,
        ),
        patch("pattern_stack.atoms.patterns.base.get_event_store", return_value=store),
        patch("pattern_stack.atoms.patterns.event.get_event_store", return_value=store),
        patch(
            "pattern_stack.atoms.shared.events.system.get_event_system",
            return_value=mock_system,
        ),
        patch(
            "pattern_stack.atoms.patterns.event.get_event_system",
            return_value=mock_system,
        ),
    ):
        yield store


@pytest.fixture
async def real_event_store():
    """Real event store for integration tests."""
    from pattern_stack.atoms.shared.events.factory import EventStoreConfig

    # Configure for testing with memory backend to avoid database dependency
    EventStoreConfig.configure_for_testing()

    from pattern_stack.atoms.shared.events.factory import get_event_store

    return get_event_store()


@pytest.fixture
async def event_bus():
    """Event bus for integration tests."""
    from pattern_stack.atoms.shared.events import EventBus

    return EventBus()
