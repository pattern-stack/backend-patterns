"""Integration tests for TransactionAPI with real database."""

from decimal import Decimal

import pytest

from examples.finance_tracker.features.transactions.models import Transaction
from examples.finance_tracker.molecules.apis import TransactionAPI


class StubPublicUser:
    """Stub user with no special permissions."""

    id = None
    is_superuser = False


class StubAdminUser:
    """Stub admin user."""

    id = None
    is_superuser = True


@pytest.mark.integration
async def test_transaction_api_with_real_model(
    db,  # type: ignore[no-untyped-def]
    test_household,  # type: ignore[no-untyped-def]
    test_account,  # type: ignore[no-untyped-def]
) -> None:
    """Test API facade with real Transaction model."""
    # Create a transaction
    transaction = Transaction(
        account_id=test_account.id,
        amount=Decimal("250.00"),
        description="Integration test transaction",
        transaction_date="2025-01-15",
        state="active",
    )
    db.add(transaction)
    await db.commit()
    await db.refresh(transaction)

    # Test with public user
    api = TransactionAPI()
    public_user = StubPublicUser()

    public_data = api.serialize_with_permissions(transaction, public_user)

    # Verify public fields present
    assert "id" in public_data
    assert "amount" in public_data
    assert "reference_number" in public_data
    assert "description" in public_data
    assert public_data["description"] == "Integration test transaction"

    # Verify owner/admin fields absent
    assert "account_id" not in public_data
    assert "created_at" not in public_data
    assert "updated_at" not in public_data

    # Test with admin
    admin_user = StubAdminUser()
    admin_data = api.serialize_with_permissions(transaction, admin_user)

    # Verify all fields present
    assert "id" in admin_data
    assert "account_id" in admin_data
    assert "created_at" in admin_data
    assert admin_data["account_id"] == str(test_account.id)


@pytest.mark.integration
async def test_transaction_api_list_serialization(
    db,  # type: ignore[no-untyped-def]
    test_household,  # type: ignore[no-untyped-def]
    test_account,  # type: ignore[no-untyped-def]
) -> None:
    """Test API facade with list of transactions."""
    # Create multiple transactions
    transactions = []
    for i in range(3):
        transaction = Transaction(
            account_id=test_account.id,
            amount=Decimal(f"{100 + i}.00"),
            description=f"Test transaction {i}",
            transaction_date="2025-01-15",
            state="active",
        )
        db.add(transaction)
        transactions.append(transaction)

    await db.commit()
    for t in transactions:
        await db.refresh(t)

    # Test list serialization with public user
    api = TransactionAPI()
    public_user = StubPublicUser()

    data_list = api.serialize_list_with_permissions(transactions, public_user)

    assert len(data_list) == 3
    # All items should have public fields
    assert all("id" in item for item in data_list)
    assert all("amount" in item for item in data_list)
    # None should have owner/admin fields
    assert all("account_id" not in item for item in data_list)
    assert all("created_at" not in item for item in data_list)


@pytest.mark.integration
async def test_transaction_api_with_null_subcategory(
    db,  # type: ignore[no-untyped-def]
    test_household,  # type: ignore[no-untyped-def]
    test_account,  # type: ignore[no-untyped-def]
) -> None:
    """Test API facade handles null subcategory_id correctly."""
    # Create transaction without subcategory
    transaction = Transaction(
        account_id=test_account.id,
        amount=Decimal("100.00"),
        description="Uncategorized transaction",
        transaction_date="2025-01-15",
        state="pending",
    )
    db.add(transaction)
    await db.commit()
    await db.refresh(transaction)

    # Test with admin to see all fields
    api = TransactionAPI()
    admin_user = StubAdminUser()

    data = api.serialize_with_permissions(transaction, admin_user)

    # Should handle null subcategory
    assert "subcategory_id" in data
    assert data["subcategory_id"] is None
    assert data["needs_categorization"] is True
    assert data["is_pending"] is True
