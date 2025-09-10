"""Test suite for EventPattern business event emission functionality.

This module tests manual business event emission via emit_event() method,
including event validation, metadata handling, and retention policies.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pytest

from pattern_stack.__tests__.atoms.patterns.test_models import (
    MinimalPattern,
    PaymentPattern,
    RentalPattern,
)
from pattern_stack.atoms.shared.events import EventCategory

# Test patterns will be created using factories with test_registry fixture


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

        # Verify event structure
        event_data = mock_event_store.emit.call_args[0][0]
        assert event_data.event_category == EventCategory.BUSINESS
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

        # Both should succeed
        assert mock_event_store.emit.call_count >= 2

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

        event_data = mock_event_store.emit.call_args[0][0]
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
        await rental.ensure_reference_number(db)
        payment = PaymentPattern(
            amount=Decimal("100.00"),
            method="credit_card",
        )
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
