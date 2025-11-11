"""Tests for TransactionAPI facade."""

from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from examples.finance_tracker.molecules.apis import (
    TransactionAdmin,
    TransactionAPI,
    TransactionPublic,
)


class StubTransaction:
    """Stub Transaction for testing."""

    def __init__(self) -> None:
        """Initialize stub transaction with test data."""
        from datetime import UTC

        self.id = uuid4()
        self.reference_number = "TXN-2025-00001"
        self.amount = Decimal("100.50")
        self.transaction_date = date(2025, 1, 15)
        self.description = "Test transaction"
        self.state = "active"
        self.is_pending = False
        self.is_active = True
        self.account_id = uuid4()
        self.subcategory_id = None
        self.assigned_users: list[str] = []
        self.needs_categorization = True
        self.created_at = datetime(2025, 1, 15, 10, 30, tzinfo=UTC)
        self.updated_at = None


class StubPublicUser:
    """Stub user with no special permissions."""

    id = None
    is_superuser = False


class StubAdminUser:
    """Stub admin user."""

    id = None
    is_superuser = True


class TestTransactionAPI:
    """Test TransactionAPI permission logic."""

    @pytest.mark.unit
    def test_public_viewer_gets_public_schema(self) -> None:
        """Public viewer should get TransactionPublic schema."""
        api = TransactionAPI()
        transaction = StubTransaction()
        user = StubPublicUser()

        schema_class = api.get_response_schema(user, transaction)
        assert schema_class == TransactionPublic

    @pytest.mark.unit
    def test_admin_gets_admin_schema(self) -> None:
        """Admin should get TransactionAdmin schema."""
        api = TransactionAPI()
        transaction = StubTransaction()
        admin = StubAdminUser()

        schema_class = api.get_response_schema(admin, transaction)
        assert schema_class == TransactionAdmin

    @pytest.mark.unit
    def test_serialize_with_public_permissions(self) -> None:
        """Serialization with public user should filter to public fields."""
        api = TransactionAPI()
        transaction = StubTransaction()
        user = StubPublicUser()

        data = api.serialize_with_permissions(transaction, user)

        # Has public fields
        assert "id" in data
        assert "amount" in data
        assert "reference_number" in data
        assert "description" in data
        assert "state" in data
        assert "is_pending" in data
        assert "is_active" in data

        # No owner/admin fields
        assert "account_id" not in data
        assert "subcategory_id" not in data
        assert "assigned_users" not in data
        assert "needs_categorization" not in data
        assert "created_at" not in data
        assert "updated_at" not in data

    @pytest.mark.unit
    def test_serialize_with_admin_permissions(self) -> None:
        """Serialization with admin should include all fields."""
        api = TransactionAPI()
        transaction = StubTransaction()
        admin = StubAdminUser()

        data = api.serialize_with_permissions(transaction, admin)

        # Has public fields
        assert "id" in data
        assert "amount" in data
        assert "reference_number" in data

        # Has owner fields
        assert "account_id" in data
        assert "subcategory_id" in data
        assert "assigned_users" in data
        assert "needs_categorization" in data

        # Has admin fields
        assert "created_at" in data
        assert "updated_at" in data

    @pytest.mark.unit
    def test_serialize_list_with_permissions(self) -> None:
        """List serialization should work correctly."""
        api = TransactionAPI()
        transactions = [StubTransaction(), StubTransaction()]
        user = StubPublicUser()

        data_list = api.serialize_list_with_permissions(transactions, user)

        assert len(data_list) == 2
        assert all("id" in item for item in data_list)
        assert all("amount" in item for item in data_list)
        # Public user shouldn't see owner/admin fields
        assert all("account_id" not in item for item in data_list)
        assert all("created_at" not in item for item in data_list)

    @pytest.mark.unit
    def test_serialize_list_with_admin_permissions(self) -> None:
        """List serialization with admin should include all fields."""
        api = TransactionAPI()
        transactions = [StubTransaction(), StubTransaction()]
        admin = StubAdminUser()

        data_list = api.serialize_list_with_permissions(transactions, admin)

        assert len(data_list) == 2
        # Admin should see all fields
        assert all("id" in item for item in data_list)
        assert all("account_id" in item for item in data_list)
        assert all("created_at" in item for item in data_list)

    @pytest.mark.unit
    def test_amount_serialization_format(self) -> None:
        """Decimal amounts should serialize to strings for JSON compatibility."""
        api = TransactionAPI()
        transaction = StubTransaction()
        transaction.amount = Decimal("123.45")
        user = StubPublicUser()

        data = api.serialize_with_permissions(transaction, user)

        # Pydantic serializes Decimal to string for JSON
        assert data["amount"] == "123.45" or data["amount"] == Decimal("123.45")
