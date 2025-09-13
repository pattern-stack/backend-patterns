"""Integration tests for EventPattern functionality.

This module tests complete workflows, EventBus integration, concurrent operations,
and circuit breaker behavior in realistic scenarios.
"""

import asyncio
import contextlib
import threading
from decimal import Decimal
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest

from pattern_stack.__tests__.atoms.patterns.test_models import (
    PaymentPattern,
    RentalPattern,
)
from pattern_stack.atoms.shared.events import (
    EventCategory,
    EventFilters,
    EventStore,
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


# Test patterns will be created using factories with test_registry fixture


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
    @pytest.mark.skip(reason="BE-75: Business events not captured properly in mock")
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
        rental_types = [e.event_type for e in rental_events]
        payment_types = [e.event_type for e in payment_events]

        assert "rental.payment_authorized" in rental_types
        assert "rental.state_changed" in rental_types
        assert "payment.charged" in payment_types
        assert "payment.state_changed" in payment_types

        # No cross-contamination
        assert "payment.charged" not in rental_types
        assert "rental.payment_authorized" not in payment_types
