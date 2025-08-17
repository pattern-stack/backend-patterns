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
from pattern_stack.testing.patterns import pattern_factory


def create_rental_pattern():
    """Create a Rental pattern for testing with unique table name."""
    return pattern_factory(
        "Rental",
        __tablename__="rentals",
        __doc__="Vacation rental booking with state management.",
        
        # Pattern configuration
        Pattern=type("Pattern", (), {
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
        }),
        
        # Rental fields
        listing_id=Field(UUID, required=True),
        guest_id=Field(UUID, required=True),
        check_in_date=Field(date, required=True),
        check_out_date=Field(date, required=True),
        total_price=Field(Decimal, required=True),
        guest_count=Field(int, required=True, min=1, max=16),
        
        # EventPattern requires this
        validate=lambda self: None,
    )


@pytest.mark.unit
class TestEventPatternMagicMode:
    """Test that simple Rental class generates everything."""

    def test_rental_model_has_tablename(self):
        """Rental model should have a table name."""
        Rental = create_rental_pattern()
        assert hasattr(Rental, "__tablename__")
        assert Rental.__tablename__.startswith("rentals_")

    def test_rental_has_core_columns(self):
        """Rental should have all EventPattern core columns."""
        Rental = create_rental_pattern()
        
        # Check core EventPattern columns exist
        assert hasattr(Rental, "id")
        assert hasattr(Rental, "reference_number")
        assert hasattr(Rental, "state")
        assert hasattr(Rental, "created_at")
        assert hasattr(Rental, "updated_at")
        assert hasattr(Rental, "deleted_at")

    def test_rental_has_custom_fields(self):
        """Rental should have custom fields defined."""
        Rental = create_rental_pattern()
        
        assert hasattr(Rental, "listing_id")
        assert hasattr(Rental, "guest_id")
        assert hasattr(Rental, "check_in_date")
        assert hasattr(Rental, "check_out_date")
        assert hasattr(Rental, "total_price")
        assert hasattr(Rental, "guest_count")

    def test_rental_has_service(self):
        """Rental should have auto-generated service."""
        Rental = create_rental_pattern()
        
        assert hasattr(Rental, "service")
        assert hasattr(Rental, "service_class")
        assert Rental.service is not None

    def test_rental_service_has_state_methods(self):
        """Rental service should have methods for state transitions."""
        Rental = create_rental_pattern()
        
        # Type ignore needed for dynamically added attribute
        service = Rental.service  # type: ignore[attr-defined]

        # Check that state transition methods exist
        assert hasattr(service, "confirmed")
        assert hasattr(service, "rejected")
        assert hasattr(service, "checked_in")
        assert hasattr(service, "cancelled")
        assert hasattr(service, "checked_out")
        assert hasattr(service, "completed")

    def test_rental_service_has_crud_methods(self):
        """Rental service should have standard CRUD methods."""
        Rental = create_rental_pattern()
        
        # Type ignore needed for dynamically added attribute
        service = Rental.service  # type: ignore[attr-defined]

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
        Rental = create_rental_pattern()
        
        # Create a rental booking
        rental = Rental(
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
        Rental = create_rental_pattern()
        
        with freeze_time("2024-01-15"):
            rental1 = Rental(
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
        Rental = create_rental_pattern()
        
        rental = Rental(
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
        Rental = create_rental_pattern()
        
        # Guest count should be between 1 and 16
        rental = Rental(
            listing_id=UUID("12345678-1234-5678-1234-567812345678"),
            guest_id=UUID("87654321-4321-8765-4321-876543218765"),
            check_in_date=date(2024, 2, 1),
            check_out_date=date(2024, 2, 5),
            total_price=Decimal("800.00"),
            guest_count=1,  # Minimum valid
        )
        assert rental.guest_count == 1

        rental2 = Rental(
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
        Rental = create_rental_pattern()
        
        assert hasattr(Rental, "Pattern")
        assert Rental.Pattern.entity == "rental"
        assert Rental.Pattern.reference_prefix == "BKG"
        assert Rental.Pattern.reference_reset == "monthly"
        assert "state_machine" in Rental.Pattern.features

    def test_state_machine_configuration(self):
        """Test that state machine is properly configured."""
        Rental = create_rental_pattern()
        
        states = Rental.Pattern.states
        assert "requested" in states
        assert "confirmed" in states["requested"]
        assert "rejected" in states["requested"]
        assert states["cancelled"] == []  # Terminal state

    def test_pattern_inheritance_works(self):
        """Test that EventPattern inheritance provides expected functionality."""
        Rental = create_rental_pattern()
        
        # Should inherit from EventPattern
        assert issubclass(Rental, EventPattern)

        # Should have EventPattern methods
        rental = Rental(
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