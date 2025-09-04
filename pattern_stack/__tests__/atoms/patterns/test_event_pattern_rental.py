"""Test EventPattern with Rental (Airbnb-style) example.

This test suite proves that EventPattern delivers real business value
through a practical rental booking system example.
"""

import uuid
from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest
from freezegun import freeze_time

from pattern_stack.atoms.patterns import EventPattern, Field


def create_rental_pattern():
    """Create a Rental pattern for testing with unique table name."""
    # Create a unique class name to avoid mapper conflicts
    unique_suffix = uuid.uuid4().hex[:8]
    class_name = f"Rental_{unique_suffix}"

    # Define the class attributes
    attrs = {
        "__tablename__": f"rentals_{unique_suffix}",
        "__doc__": "Vacation rental booking with state management.",
        # Pattern configuration
        "Pattern": type(
            "Pattern",
            (),
            {
                "entity": "rental",
                "reference_prefix": "BKG",
                "reference_reset": "monthly",
                "states": {
                    "requested": ["confirmed", "rejected"],
                    "confirmed": ["checked_in", "cancelled"],
                    "checked_in": ["checked_out"],
                    "checked_out": ["completed"],
                    "cancelled": [],  # Terminal
                    "rejected": [],  # Terminal
                    "completed": [],  # Terminal
                },
                "initial_state": "requested",
                "features": ["state_machine", "audit", "soft_delete"],
            },
        ),
        # Rental fields
        "listing_id": Field(UUID, required=True),
        "guest_id": Field(UUID, required=True),
        "check_in_date": Field(date, required=True),
        "check_out_date": Field(date, required=True),
        "total_price": Field(Decimal, required=True),
        "guest_count": Field(int, required=True, min=1, max=16),
    }

    # Create the class dynamically with EventPattern as base
    return type(class_name, (EventPattern,), attrs)


@pytest.mark.unit
class TestEventPatternMagicMode:
    """Test that simple Rental class generates everything."""

    def test_rental_model_has_tablename(self):
        """Rental model should have a table name."""
        rental_class = create_rental_pattern()

        # Should have tablename ending with unique suffix
        assert hasattr(rental_class, "__tablename__")
        assert rental_class.__tablename__.startswith("rentals_")

    def test_rental_has_core_columns(self):
        """Rental should have core columns from EventPattern."""
        rental_class = create_rental_pattern()

        # From BasePattern and EventPattern
        assert hasattr(rental_class, "id")
        assert hasattr(rental_class, "created_at")
        assert hasattr(rental_class, "updated_at")
        assert hasattr(rental_class, "reference_number")
        assert hasattr(rental_class, "state")

    def test_rental_has_custom_fields(self):
        """Rental should have the custom business fields."""
        rental_class = create_rental_pattern()

        # Business fields
        assert hasattr(rental_class, "listing_id")
        assert hasattr(rental_class, "guest_id")
        assert hasattr(rental_class, "check_in_date")
        assert hasattr(rental_class, "check_out_date")
        assert hasattr(rental_class, "total_price")
        assert hasattr(rental_class, "guest_count")

    @pytest.mark.skip(reason="Service generation not yet implemented")
    def test_rental_has_service(self):
        """Rental should have auto-generated service."""
        rental_class = create_rental_pattern()

        assert hasattr(rental_class, "service")
        assert hasattr(rental_class, "service_class")
        assert rental_class.service is not None

    @pytest.mark.skip(reason="Service generation not yet implemented")
    def test_rental_service_has_state_methods(self):
        """Rental service should have methods for state transitions."""
        rental_class = create_rental_pattern()

        # Type ignore needed for dynamically added attribute
        service = rental_class.service  # type: ignore[attr-defined]

        # Check that state transition methods exist
        assert hasattr(service, "confirmed")
        assert hasattr(service, "rejected")
        assert hasattr(service, "checked_in")
        assert hasattr(service, "cancelled")
        assert hasattr(service, "checked_out")
        assert hasattr(service, "completed")


@pytest.mark.unit
class TestBusinessScenario:
    """Test realistic business scenarios with rental booking."""

    @freeze_time("2024-01-15 10:00:00")
    @pytest.mark.asyncio
    async def test_rental_booking_flow(self, db):
        """Test complete rental booking lifecycle."""
        rental_class = create_rental_pattern()

        # Create a rental booking
        rental = rental_class(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 2, 1),
            check_out_date=date(2024, 2, 5),
            total_price=Decimal("800.00"),
            guest_count=4,
        )

        # Check initial state and generate reference number via DB sequence
        assert rental.state == "requested"
        await rental.ensure_reference_number(db)
        assert rental.reference_number.startswith("BKG-2024-01-")

    @pytest.mark.asyncio
    async def test_reference_number_generation(self, db):
        """Test that reference numbers are generated correctly via DB sequence."""
        rental_class = create_rental_pattern()

        with freeze_time("2024-01-15"):
            rental1 = rental_class(
                listing_id=UUID("12345678-1234-5678-1234-567812345678"),
                guest_id=UUID("87654321-4321-8765-4321-876543218765"),
                check_in_date=date(2024, 2, 1),
                check_out_date=date(2024, 2, 5),
                total_price=Decimal("800.00"),
                guest_count=2,
            )
            await rental1.ensure_reference_number(db)
            assert rental1.reference_number.startswith("BKG-2024-01-")

        with freeze_time("2024-02-15"):
            rental2 = rental_class(
                listing_id=UUID("12345678-1234-5678-1234-567812345678"),
                guest_id=UUID("87654321-4321-8765-4321-876543218765"),
                check_in_date=date(2024, 3, 1),
                check_out_date=date(2024, 3, 5),
                total_price=Decimal("900.00"),
                guest_count=3,
            )
            # February should have different month
            await rental2.ensure_reference_number(db)
            assert rental2.reference_number.startswith("BKG-2024-02-")

    def test_state_transitions(self):
        """Test that state transitions work correctly."""
        rental_class = create_rental_pattern()

        rental = rental_class(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 2, 1),
            check_out_date=date(2024, 2, 5),
            total_price=Decimal("800.00"),
            guest_count=2,
        )

        # Initial state
        assert rental.state == "requested"
        assert rental.can_transition_to("confirmed")
        assert rental.can_transition_to("rejected")
        assert not rental.can_transition_to("checked_in")

        # Confirm the booking
        rental.transition_to("confirmed")
        assert rental.state == "confirmed"
        assert rental.can_transition_to("checked_in")
        assert rental.can_transition_to("cancelled")
        assert not rental.can_transition_to("rejected")

        # Check in
        rental.transition_to("checked_in")
        assert rental.state == "checked_in"
        assert rental.can_transition_to("checked_out")
        assert not rental.can_transition_to("cancelled")

        # Check out
        rental.transition_to("checked_out")
        assert rental.state == "checked_out"
        assert rental.can_transition_to("completed")

        # Complete
        rental.transition_to("completed")
        assert rental.state == "completed"
        # Terminal state - no transitions allowed
        assert rental.get_allowed_transitions() == []

    def test_invalid_state_transition(self):
        """Test that invalid transitions raise errors."""
        from pattern_stack.atoms.patterns.event import InvalidStateTransitionError

        rental_class = create_rental_pattern()

        rental = rental_class(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 2, 1),
            check_out_date=date(2024, 2, 5),
            total_price=Decimal("800.00"),
            guest_count=2,
        )

        # Can't go directly from requested to checked_in
        with pytest.raises(InvalidStateTransitionError) as exc_info:
            rental.transition_to("checked_in")

        assert "Cannot transition from 'requested' to 'checked_in'" in str(
            exc_info.value
        )
        assert exc_info.value.current_state == "requested"
        assert exc_info.value.target_state == "checked_in"

    def test_soft_delete(self):
        """Test soft delete functionality."""
        rental_class = create_rental_pattern()

        rental = rental_class(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 2, 1),
            check_out_date=date(2024, 2, 5),
            total_price=Decimal("800.00"),
            guest_count=2,
        )

        # Initially not deleted
        assert not rental.is_deleted
        assert rental.deleted_at is None

        # Soft delete
        rental.soft_delete()
        assert rental.is_deleted
        assert rental.deleted_at is not None

        # Restore
        rental.restore()
        assert not rental.is_deleted
        assert rental.deleted_at is None


@pytest.mark.unit
class TestStateTransitionHooks:
    """Test state transition hook functionality."""

    def test_transition_hooks_are_called(self):
        """Test that on_enter and on_exit hooks are called."""
        call_log = []

        # Create a rental with hooks
        def on_exit_requested(self):
            call_log.append("exit_requested")

        def on_enter_confirmed(self):
            call_log.append("enter_confirmed")

        # Create unique class with hooks
        unique_suffix = uuid.uuid4().hex[:8]
        rental_with_hooks_class = type(
            f"RentalWithHooks_{unique_suffix}",
            (EventPattern,),
            {
                "__tablename__": f"rentals_{unique_suffix}",
                "Pattern": type(
                    "Pattern",
                    (),
                    {
                        "entity": "rental",
                        "reference_prefix": "BKG",
                        "states": {
                            "requested": ["confirmed"],
                            "confirmed": [],
                        },
                        "initial_state": "requested",
                    },
                ),
                "listing_id": Field(UUID, required=True),
                "guest_id": Field(UUID, required=True),
                "check_in_date": Field(date, required=True),
                "check_out_date": Field(date, required=True),
                "total_price": Field(Decimal, required=True),
                "guest_count": Field(int, required=True),
                "on_exit_requested": on_exit_requested,
                "on_enter_confirmed": on_enter_confirmed,
            },
        )

        rental = rental_with_hooks_class(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 2, 1),
            check_out_date=date(2024, 2, 5),
            total_price=Decimal("800.00"),
            guest_count=2,
        )

        # Transition and check hooks were called
        rental.transition_to("confirmed")
        assert call_log == ["exit_requested", "enter_confirmed"]

    def test_hook_errors_prevent_transition(self):
        """Test that errors in hooks prevent state transition."""
        from pattern_stack.atoms.patterns.event import StateTransitionHookError

        def on_exit_requested(self):
            raise ValueError("Cannot leave requested state")

        # Create unique class with error hook
        unique_suffix = uuid.uuid4().hex[:8]
        rental_with_error_class = type(
            f"RentalWithError_{unique_suffix}",
            (EventPattern,),
            {
                "__tablename__": f"rentals_{unique_suffix}",
                "Pattern": type(
                    "Pattern",
                    (),
                    {
                        "entity": "rental",
                        "states": {
                            "requested": ["confirmed"],
                            "confirmed": [],
                        },
                        "initial_state": "requested",
                    },
                ),
                "listing_id": Field(UUID, required=True),
                "guest_id": Field(UUID, required=True),
                "check_in_date": Field(date, required=True),
                "check_out_date": Field(date, required=True),
                "total_price": Field(Decimal, required=True),
                "guest_count": Field(int, required=True),
                "on_exit_requested": on_exit_requested,
            },
        )

        rental = rental_with_error_class(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 2, 1),
            check_out_date=date(2024, 2, 5),
            total_price=Decimal("800.00"),
            guest_count=2,
        )

        # Hook error should prevent transition
        with pytest.raises(StateTransitionHookError) as exc_info:
            rental.transition_to("confirmed")

        assert "on_exit_requested" in str(exc_info.value)
        assert "Cannot leave requested state" in str(exc_info.value)
        # State should not have changed
        assert rental.state == "requested"
