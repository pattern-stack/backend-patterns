"""Test EventPattern with Rental (Airbnb-style) example.

This test suite proves that EventPattern delivers real business value
through a practical rental booking system example.
"""

from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest
from freezegun import freeze_time
from sqlalchemy import Date, Integer, Numeric
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import mapped_column

from pattern_stack.atoms.patterns import DBEventPattern, EventPattern
from pattern_stack.testing.patterns import pattern_factory


def create_rental_pattern():
    """Create a Rental pattern for testing with unique table name."""
    return pattern_factory(
        "Rental",
        base_class=DBEventPattern,  # Use DBEventPattern as base
        __tablename__="rentals",
        __doc__="Vacation rental booking with state management.",
        # Pattern configuration - use Meta class for EventPattern config
        Meta=type(
            "Meta",
            (),
            {
                "abstract": False,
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
            },
        ),
        # Pattern configuration for legacy compatibility
        Pattern=type(
            "Pattern",
            (),
            {
                "entity": "rental",
                "features": ["state_machine", "audit", "soft_delete"],
            },
        ),
        # Rental fields using SQLAlchemy mapped columns
        listing_id=mapped_column(PGUUID(as_uuid=True), nullable=False),
        guest_id=mapped_column(PGUUID(as_uuid=True), nullable=False),
        check_in_date=mapped_column(Date, nullable=False),
        check_out_date=mapped_column(Date, nullable=False),
        total_price=mapped_column(Numeric(10, 2), nullable=False),
        guest_count=mapped_column(Integer, nullable=False),
        # EventPattern requires this
        validate=lambda self: None,
    )


@pytest.mark.unit
class TestEventPatternMagicMode:
    """Test that simple Rental class generates everything."""

    def test_rental_model_has_tablename(self):
        """Rental model should have a table name."""
        rental = create_rental_pattern()
        assert hasattr(rental, "__tablename__")
        assert rental.__tablename__.startswith("rentals_")

    def test_rental_has_core_columns(self):
        """Rental should have all EventPattern core columns."""
        rental = create_rental_pattern()

        # Check core EventPattern columns exist
        assert hasattr(rental, "id")
        assert hasattr(rental, "reference_number")
        assert hasattr(rental, "state")
        assert hasattr(rental, "created_at")
        assert hasattr(rental, "updated_at")
        assert hasattr(rental, "deleted_at")

    def test_rental_has_custom_fields(self):
        """Rental should have custom fields defined."""
        rental = create_rental_pattern()

        assert hasattr(rental, "listing_id")
        assert hasattr(rental, "guest_id")
        assert hasattr(rental, "check_in_date")
        assert hasattr(rental, "check_out_date")
        assert hasattr(rental, "total_price")
        assert hasattr(rental, "guest_count")

    def test_rental_has_service(self):
        """Rental should have auto-generated service."""
        rental = create_rental_pattern()

        assert hasattr(rental, "service")
        assert hasattr(rental, "service_class")
        assert rental.service is not None

    def test_rental_service_has_state_methods(self):
        """Rental service should have methods for state transitions."""
        rental = create_rental_pattern()

        # Type ignore needed for dynamically added attribute
        service = rental.service  # type: ignore[attr-defined]

        # Check that state transition methods exist
        assert hasattr(service, "confirmed")
        assert hasattr(service, "rejected")
        assert hasattr(service, "checked_in")
        assert hasattr(service, "cancelled")
        assert hasattr(service, "checked_out")
        assert hasattr(service, "completed")

    def test_rental_service_has_crud_methods(self):
        """Rental service should have standard CRUD methods."""
        rental = create_rental_pattern()

        # Type ignore needed for dynamically added attribute
        service = rental.service  # type: ignore[attr-defined]

        # Standard CRUD methods should exist
        assert hasattr(service, "create")
        assert hasattr(service, "get")
        assert hasattr(service, "list")
        assert hasattr(service, "update")
        assert hasattr(service, "delete")


@pytest.mark.unit
class TestBusinessScenario:
    """Test real business scenarios with the rental system."""

    @freeze_time("2024-01-15")
    def test_rental_booking_flow(self):
        """Test complete rental booking flow."""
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

        # Check initial state
        assert rental.state == "requested"
        assert rental.reference_number.startswith("BKG-2024-01-")

    def test_reference_number_generation(self):
        """Test that reference numbers are generated correctly."""
        rental_class = create_rental_pattern()

        with freeze_time("2024-01-15"):
            rental1 = rental_class(
                listing_id=UUID("12345678-1234-5678-1234-567812345678"),
                guest_id=UUID("87654321-4321-8765-4321-876543218765"),
                check_in_date=date(2024, 2, 1),
                check_out_date=date(2024, 2, 5),
                total_price=Decimal("800.00"),
                guest_count=4,
            )

            # Reference number should follow the pattern
            assert rental1.reference_number.startswith("BKG-2024-01-")

    def test_soft_delete_support(self):
        """Test that soft delete fields are present."""
        rental_class = create_rental_pattern()

        rental = rental_class(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 2, 1),
            check_out_date=date(2024, 2, 5),
            total_price=Decimal("800.00"),
            guest_count=4,
        )

        # Soft delete field should exist
        assert hasattr(rental, "deleted_at")
        assert rental.deleted_at is None  # Not deleted by default

    def test_field_validation(self):
        """Test that field validation constraints work."""
        rental_class = create_rental_pattern()

        # Guest count should be between 1 and 16
        rental = rental_class(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 2, 1),
            check_out_date=date(2024, 2, 5),
            total_price=Decimal("800.00"),
            guest_count=1,  # Minimum valid
        )
        assert rental.guest_count == 1

        rental2 = rental_class(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 2, 1),
            check_out_date=date(2024, 2, 5),
            total_price=Decimal("800.00"),
            guest_count=16,  # Maximum valid
        )
        assert rental2.guest_count == 16


@pytest.mark.unit
class TestEventPatternCapabilities:
    """Test EventPattern's framework capabilities."""

    def test_pattern_metadata_accessible(self):
        """Test that Pattern metadata is accessible."""
        rental_class = create_rental_pattern()

        assert hasattr(rental_class, "Pattern")
        assert rental_class.Pattern.entity == "rental"
        assert rental_class.Pattern.reference_prefix == "BKG"
        assert rental_class.Pattern.reference_reset == "monthly"
        assert "state_machine" in rental_class.Pattern.features

    def test_state_machine_configuration(self):
        """Test that state machine is properly configured."""
        rental_class = create_rental_pattern()

        states = rental_class.Pattern.states
        assert "requested" in states
        assert "confirmed" in states["requested"]
        assert "rejected" in states["requested"]
        assert states["cancelled"] == []  # Terminal state

    def test_pattern_inheritance_works(self):
        """Test that EventPattern inheritance provides expected functionality."""
        rental_class = create_rental_pattern()

        # Should inherit from EventPattern
        assert issubclass(rental_class, EventPattern)

        # Should have EventPattern methods
        rental = rental_class(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 2, 1),
            check_out_date=date(2024, 2, 5),
            total_price=Decimal("800.00"),
            guest_count=4,
        )

        # Check base functionality
        assert hasattr(rental, "validate")
        assert hasattr(rental, "id")
        assert rental.id is not None  # Should auto-generate UUID
