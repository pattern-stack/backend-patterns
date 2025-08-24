"""Shared test models for EventPattern tests.

This module provides test models for EventPattern tests.
To avoid SQLAlchemy metadata conflicts, models use the extend_existing=True
option in their __table_args__.
"""

from decimal import Decimal
from typing import ClassVar
from uuid import UUID

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns.event import EventPattern


class RentalPattern(EventPattern):
    """Test pattern simulating a rental workflow."""

    __tablename__ = "test_rentals"
    __table_args__: ClassVar = {"extend_existing": True}

    class Pattern:
        entity = "rental"
        reference_prefix = "RNT"
        states: ClassVar[dict[str, list[str]]] = {
            "requested": ["confirmed", "rejected"],
            "confirmed": ["checked_in", "cancelled"],
            "checked_in": ["checked_out"],
            "checked_out": [],
            "cancelled": [],
            "rejected": [],
        }
        initial_state = "requested"
        emit_state_transitions = True
        events: ClassVar[list[str]] = [
            "rental.payment_authorized",
            "rental.check_in_complete",
            "rental.damage_reported",
        ]
        event_retention = "90d"

    listing_id: Mapped[UUID] = mapped_column(nullable=False)
    guest_id: Mapped[UUID] = mapped_column(nullable=False)
    total_price: Mapped[Decimal] = mapped_column(nullable=False)


class PaymentPattern(EventPattern):
    """Test pattern for payment processing."""

    __tablename__ = "test_payments"
    __table_args__: ClassVar = {"extend_existing": True}

    class Pattern:
        entity = "payment"
        reference_prefix = "PAY"
        states: ClassVar[dict[str, list[str]]] = {
            "pending": ["processing", "failed"],
            "processing": ["completed", "failed"],
            "completed": [],
            "failed": ["pending"],  # Can retry
        }
        initial_state = "pending"
        emit_state_transitions = True
        events: ClassVar[list[str]] = ["payment.charged", "payment.refunded"]
        event_retention = "7y"  # Financial records kept longer

    amount: Mapped[Decimal] = mapped_column(nullable=False)
    method: Mapped[str] = mapped_column(String(50), nullable=False)


class MinimalPattern(EventPattern):
    """Test pattern with minimal configuration."""

    __tablename__ = "test_minimal"
    __table_args__: ClassVar = {"extend_existing": True}

    class Pattern:
        entity = "minimal"
        reference_prefix = "MIN"
        states: ClassVar[dict[str, list[str]]] = {}
        initial_state = "draft"
        emit_state_transitions = True
        # No events or retention configured - test defaults

    value: Mapped[str] = mapped_column(String(100), nullable=True)


class NoTransitionPattern(EventPattern):
    """Test pattern with state transitions disabled."""

    __tablename__ = "test_no_transitions"
    __table_args__: ClassVar = {"extend_existing": True}

    class Pattern:
        entity = "no_transition"
        reference_prefix = "NTR"
        states: ClassVar[dict[str, list[str]]] = {
            "active": ["inactive"],
            "inactive": ["active"],
        }
        initial_state = "active"
        emit_state_transitions = False  # Explicitly disabled

    data: Mapped[str] = mapped_column(String(100), nullable=True)
