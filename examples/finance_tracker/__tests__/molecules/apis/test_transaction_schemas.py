"""Tests for transaction permission-based schemas."""

from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from examples.finance_tracker.molecules.apis.transaction_schemas import (
    TransactionAdmin,
    TransactionOwner,
    TransactionPublic,
)


class TestTransactionPublicSchema:
    """Test TransactionPublic schema."""

    @pytest.mark.unit
    def test_public_schema_has_minimal_fields(self) -> None:
        """Public schema should have only basic transaction fields."""
        data = TransactionPublic(
            id=uuid4(),
            reference_number="TXN-2025-00001",
            amount=Decimal("100.50"),
            transaction_date=date(2025, 1, 15),
            description="Test transaction",
            state="active",
            is_pending=False,
            is_active=True,
        )

        assert data.id is not None
        assert data.amount == Decimal("100.50")
        assert data.reference_number == "TXN-2025-00001"
        assert data.state == "active"

        # Should not have owner/admin fields
        assert not hasattr(data, "account_id")
        assert not hasattr(data, "created_at")

    @pytest.mark.unit
    def test_public_schema_from_attributes(self) -> None:
        """Public schema should support from_attributes mode."""
        # Verify config is set
        assert TransactionPublic.model_config["from_attributes"] is True


class TestTransactionOwnerSchema:
    """Test TransactionOwner schema."""

    @pytest.mark.unit
    def test_owner_schema_extends_public(self) -> None:
        """Owner schema should include all public fields plus ownership info."""
        data = TransactionOwner(
            id=uuid4(),
            reference_number="TXN-2025-00001",
            amount=Decimal("100.50"),
            transaction_date=date(2025, 1, 15),
            description="Test transaction",
            state="active",
            is_pending=False,
            is_active=True,
            # Owner-specific fields
            account_id=uuid4(),
            subcategory_id=uuid4(),
            assigned_users=["user-id-1", "user-id-2"],
            needs_categorization=False,
        )

        # Has public fields
        assert data.amount == Decimal("100.50")
        assert data.reference_number == "TXN-2025-00001"

        # Has owner fields
        assert data.account_id is not None
        assert len(data.assigned_users) == 2
        assert data.needs_categorization is False

        # Still no admin fields
        assert not hasattr(data, "created_at")

    @pytest.mark.unit
    def test_owner_schema_with_null_subcategory(self) -> None:
        """Owner schema should handle null subcategory_id."""
        data = TransactionOwner(
            id=uuid4(),
            reference_number="TXN-2025-00001",
            amount=Decimal("100.50"),
            transaction_date=date(2025, 1, 15),
            description="Test transaction",
            state="pending",
            is_pending=True,
            is_active=False,
            account_id=uuid4(),
            subcategory_id=None,  # Not categorized yet
            assigned_users=[],
            needs_categorization=True,
        )

        assert data.subcategory_id is None
        assert data.needs_categorization is True


class TestTransactionAdminSchema:
    """Test TransactionAdmin schema."""

    @pytest.mark.unit
    def test_admin_schema_has_all_fields(self) -> None:
        """Admin schema should include all fields including audit trail."""
        from datetime import UTC

        data = TransactionAdmin(
            id=uuid4(),
            reference_number="TXN-2025-00001",
            amount=Decimal("100.50"),
            transaction_date=date(2025, 1, 15),
            description="Test transaction",
            state="active",
            is_pending=False,
            is_active=True,
            account_id=uuid4(),
            subcategory_id=None,
            assigned_users=[],
            needs_categorization=True,
            # Admin-specific fields
            created_at=datetime(2025, 1, 15, 10, 30, tzinfo=UTC),
            updated_at=None,
        )

        # Has public fields
        assert data.amount == Decimal("100.50")
        assert data.reference_number == "TXN-2025-00001"

        # Has owner fields
        assert data.account_id is not None

        # Has admin fields
        assert data.created_at is not None
        assert isinstance(data.created_at, datetime)
        assert data.updated_at is None

    @pytest.mark.unit
    def test_admin_schema_with_updated_at(self) -> None:
        """Admin schema should handle updated_at timestamp."""
        from datetime import UTC

        now = datetime(2025, 1, 15, 10, 30, tzinfo=UTC)
        updated = datetime(2025, 1, 15, 14, 45, tzinfo=UTC)

        data = TransactionAdmin(
            id=uuid4(),
            reference_number="TXN-2025-00001",
            amount=Decimal("100.50"),
            transaction_date=date(2025, 1, 15),
            description="Test transaction",
            state="active",
            is_pending=False,
            is_active=True,
            account_id=uuid4(),
            subcategory_id=uuid4(),
            assigned_users=["user-1"],
            needs_categorization=False,
            created_at=now,
            updated_at=updated,
        )

        assert data.created_at == now
        assert data.updated_at == updated
        assert data.updated_at > data.created_at
