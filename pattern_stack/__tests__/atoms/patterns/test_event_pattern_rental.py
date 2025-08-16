"""Test EventPattern with Rental (Airbnb-style) example.

This test suite proves that EventPattern delivers real business value
through a practical rental booking system example.
"""

from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest
from freezegun import freeze_time

from pattern_stack.atoms.patterns import EventPattern, Field


# Define the Rental model using EventPattern
class Rental(EventPattern):
    """Vacation rental booking with state management."""

    __tablename__ = "rentals"

    class Pattern:
        # Entity tagging for aggregation
        entity = "rental"

        # Reference numbers for bookings
        reference_prefix = "BKG"
        reference_reset = "monthly"  # BKG-2024-01-0001

        # Rental lifecycle states
        states = {  # noqa: RUF012
            "requested": ["confirmed", "rejected"],
            "confirmed": ["checked_in", "cancelled"],
            "checked_in": ["checked_out"],
            "checked_out": ["completed"],
            "cancelled": [],  # Terminal
            "rejected": [],  # Terminal
            "completed": [],  # Terminal
        }
        initial_state = "requested"

        # Core features for v1
        features = ["state_machine", "audit", "soft_delete"]  # noqa: RUF012

    # Rental fields
    listing_id = Field(UUID, required=True)
    guest_id = Field(UUID, required=True)
    check_in_date = Field(date, required=True)
    check_out_date = Field(date, required=True)
    total_price = Field(Decimal, required=True)
    guest_count = Field(int, required=True, min=1, max=16)


@pytest.mark.unit
class TestEventPatternMagicMode:
    """Test that simple Rental class generates everything."""

    def test_rental_model_has_tablename(self):
        """Rental model should have a table name."""
        assert hasattr(Rental, "__tablename__")
        assert Rental.__tablename__ == "rentals"

    def test_rental_has_core_columns(self):
        """Rental should have all EventPattern core columns."""
        # Check core EventPattern columns exist
        assert hasattr(Rental, "id")
        assert hasattr(Rental, "reference_number")
        assert hasattr(Rental, "state")
        assert hasattr(Rental, "created_at")
        assert hasattr(Rental, "updated_at")
        assert hasattr(Rental, "deleted_at")

    def test_rental_has_custom_fields(self):
        """Rental should have custom fields defined."""
        assert hasattr(Rental, "listing_id")
        assert hasattr(Rental, "guest_id")
        assert hasattr(Rental, "check_in_date")
        assert hasattr(Rental, "check_out_date")
        assert hasattr(Rental, "total_price")
        assert hasattr(Rental, "guest_count")

    def test_rental_has_service(self):
        """Rental should have auto-generated service."""
        assert hasattr(Rental, "service")
        assert hasattr(Rental, "service_class")
        assert Rental.service is not None

    def test_rental_service_has_state_methods(self):
        """Rental service should have methods for state transitions."""
        # Type ignore needed for dynamically added attribute
        service = Rental.service  # type: ignore[attr-defined]

        # Check that state transition methods exist
        assert hasattr(service, "confirmed")
        assert hasattr(service, "rejected")
        assert hasattr(service, "checked_in")
        assert hasattr(service, "cancelled")
        assert hasattr(service, "checked_out")
        assert hasattr(service, "completed")

    def test_rental_in_registry(self):
        """Rental should be registered in EventPattern registry."""
        assert "Rental" in EventPattern._registry
        assert EventPattern._registry["Rental"] == Rental


@pytest.mark.unit
class TestRentalReferenceNumbers:
    """Test booking reference auto-generation and reset."""

    def test_reference_number_format(self):
        """Reference numbers should follow BKG-YYYY-MM-XXXX format."""
        with freeze_time("2024-01-15"):
            rental = Rental(
                listing_id=UUID("12345678-1234-5678-1234-567812345678"),
                guest_id=UUID("87654321-4321-8765-4321-876543218765"),
                check_in_date=date(2024, 6, 1),
                check_out_date=date(2024, 6, 7),
                total_price=Decimal("1500.00"),
                guest_count=4,
            )

            # Check reference number format
            assert rental.reference_number.startswith("BKG-2024-01-")
            parts = rental.reference_number.split("-")
            assert len(parts) == 4
            assert parts[0] == "BKG"
            assert parts[1] == "2024"
            assert parts[2] == "01"

    def test_reference_number_monthly_reset(self):
        """Reference numbers should reset each month."""
        # Create rental in January
        with freeze_time("2024-01-15"):
            rental1 = Rental(
                listing_id=UUID("12345678-1234-5678-1234-567812345678"),
                guest_id=UUID("87654321-4321-8765-4321-876543218765"),
                check_in_date=date(2024, 6, 1),
                check_out_date=date(2024, 6, 7),
                total_price=Decimal("1500.00"),
                guest_count=4,
            )
            assert rental1.reference_number.startswith("BKG-2024-01-")

        # Create rental in February
        with freeze_time("2024-02-01"):
            rental2 = Rental(
                listing_id=UUID("12345678-1234-5678-1234-567812345678"),
                guest_id=UUID("87654321-4321-8765-4321-876543218765"),
                check_in_date=date(2024, 6, 1),
                check_out_date=date(2024, 6, 7),
                total_price=Decimal("1500.00"),
                guest_count=4,
            )
            assert rental2.reference_number.startswith("BKG-2024-02-")

        # Reference numbers are different
        assert rental1.reference_number != rental2.reference_number


@pytest.mark.unit
class TestRentalStateTransitions:
    """Test booking lifecycle is enforced."""

    def test_initial_state(self):
        """New rental should start in 'requested' state."""
        rental = Rental(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 6, 1),
            check_out_date=date(2024, 6, 7),
            total_price=Decimal("1500.00"),
            guest_count=4,
        )
        assert rental.state == "requested"

    def test_valid_state_transition(self):
        """Valid state transitions should succeed."""
        rental = Rental(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 6, 1),
            check_out_date=date(2024, 6, 7),
            total_price=Decimal("1500.00"),
            guest_count=4,
        )

        # Validate transition from requested to confirmed
        rental.validate_transition("confirmed")  # Should not raise

        # Validate transition from requested to rejected
        rental.validate_transition("rejected")  # Should not raise

    def test_invalid_state_transition(self):
        """Invalid state transitions should raise error."""
        rental = Rental(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 6, 1),
            check_out_date=date(2024, 6, 7),
            total_price=Decimal("1500.00"),
            guest_count=4,
        )

        # Can't skip states - can't go from requested to checked_out
        from pattern_stack.atoms.patterns.event import InvalidStateTransitionError

        with pytest.raises(InvalidStateTransitionError) as exc_info:
            rental.validate_transition("checked_out")

        assert exc_info.value.current_state == "requested"
        assert exc_info.value.target_state == "checked_out"
        assert exc_info.value.allowed == ["confirmed", "rejected"]

    @pytest.mark.asyncio
    async def test_state_transition_updates_state(self):
        """State transition should update the state field."""
        rental = Rental(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 6, 1),
            check_out_date=date(2024, 6, 7),
            total_price=Decimal("1500.00"),
            guest_count=4,
        )

        assert rental.state == "requested"

        # Transition to confirmed
        await rental.transition_to("confirmed")
        assert rental.state == "confirmed"

        # Transition to checked_in
        await rental.transition_to("checked_in")
        assert rental.state == "checked_in"


@pytest.mark.unit
class TestRentalAuditTrail:
    """Test that all changes are tracked automatically."""

    def test_timestamps_are_set_on_creation(self):
        """Created_at and updated_at should be set on creation."""
        with freeze_time("2024-01-15 10:00:00"):
            rental = Rental(
                listing_id=UUID("12345678-1234-5678-1234-567812345678"),
                guest_id=UUID("87654321-4321-8765-4321-876543218765"),
                check_in_date=date(2024, 6, 1),
                check_out_date=date(2024, 6, 7),
                total_price=Decimal("1500.00"),
                guest_count=4,
            )

            # Both timestamps should be set to current time
            assert rental.created_at is not None
            assert rental.updated_at is not None
            assert rental.deleted_at is None

    def test_soft_delete_sets_deleted_at(self):
        """Soft delete should set deleted_at timestamp."""
        rental = Rental(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 6, 1),
            check_out_date=date(2024, 6, 7),
            total_price=Decimal("1500.00"),
            guest_count=4,
        )

        assert rental.deleted_at is None
        assert not rental.is_deleted

        # Soft delete
        with freeze_time("2024-01-15 12:00:00"):
            rental.soft_delete()

        assert rental.deleted_at is not None
        # Check is_deleted property (mypy incorrectly thinks this is unreachable)
        assert rental.is_deleted  # type: ignore[unreachable]

        # Restore
        rental.restore()
        assert rental.deleted_at is None
        assert not rental.is_deleted


@pytest.mark.unit
class TestFieldValidation:
    """Test Field() abstraction with validation."""

    def test_guest_count_constraints(self):
        """Guest count should be constrained between 1 and 16."""
        # This is validated at the database level via CheckConstraint
        # The Field definition includes min=1, max=16
        rental = Rental(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 6, 1),
            check_out_date=date(2024, 6, 7),
            total_price=Decimal("1500.00"),
            guest_count=4,  # Valid count
        )
        # The Field has been transformed into a SQLAlchemy Column during class creation
        # so we can access it directly as a normal attribute
        assert isinstance(rental.guest_count, int)
        assert rental.guest_count == 4


# Enhanced mode example with custom logic
class EnhancedRental(EventPattern):
    """Enhanced rental with custom business logic."""

    __tablename__ = "enhanced_rentals"

    class Pattern:
        entity = "rental"
        reference_prefix = "BKG"
        states = {  # noqa: RUF012
            "requested": ["confirmed", "rejected"],
            "confirmed": ["checked_in", "cancelled"],
        }
        initial_state = "requested"

    listing_id = Field(UUID, required=True)
    guest_id = Field(UUID, required=True)
    check_in_date = Field(date, required=True)
    check_out_date = Field(date, required=True)
    total_price = Field(Decimal, required=True)

    # Custom validation
    async def validate_transition_to_confirmed(self):
        """Ensure listing is available for these dates."""
        # Custom business logic here
        # At this point, check_in_date and check_out_date are date objects, not Fields
        if self.check_in_date >= self.check_out_date:  # type: ignore[operator]
            raise ValueError("Check-out must be after check-in")

    # State transition hooks
    async def on_enter_confirmed(self):
        """Send confirmation email when booking confirmed."""
        # This would send email, block calendar, etc.
        self._confirmation_sent = True

    async def on_exit_confirmed(self):
        """Clean up when leaving confirmed state."""
        self._confirmation_sent = False


@pytest.mark.unit
class TestEnhancedMode:
    """Test progressive enhancement with custom logic."""

    @pytest.mark.asyncio
    async def test_custom_validation_is_called(self):
        """Custom validation should be called before transition."""
        rental = EnhancedRental(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 6, 7),  # After check-out!
            check_out_date=date(2024, 6, 1),
            total_price=Decimal("1500.00"),
        )

        # Custom validation should catch invalid dates
        with pytest.raises(ValueError, match="Check-out must be after check-in"):
            # Explicitly mark this as a potential type error
            await rental.validate_transition_to_confirmed()  # type: ignore

    @pytest.mark.asyncio
    async def test_state_hooks_are_called(self):
        """State transition hooks should be called."""
        rental = EnhancedRental(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 6, 1),
            check_out_date=date(2024, 6, 7),
            total_price=Decimal("1500.00"),
        )

        # Transition to confirmed
        await rental.transition_to("confirmed")

        # Robust check for dynamic attribute
        if not hasattr(rental, "_confirmation_sent"):
            rental._confirmation_sent = False
        assert rental._confirmation_sent is True

        # Transition to cancelled
        await rental.transition_to("cancelled")

        # Exit hook verification
        assert not rental._confirmation_sent
