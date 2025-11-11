"""Transaction API facade with permission-based field filtering.

Demonstrates using SchemaBasedAPIBase to automatically filter response
fields based on viewer permissions (public/owner/admin).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from examples.finance_tracker.molecules.apis.transaction_schemas import (
    TransactionAdmin,
    TransactionOwner,
    TransactionPublic,
)
from pattern_stack.molecules.apis import SchemaBasedAPIBase

if TYPE_CHECKING:
    from examples.finance_tracker.features.transactions.models import Transaction


class TransactionAPI(
    SchemaBasedAPIBase[
        "Transaction",
        TransactionPublic,
        TransactionOwner,
        TransactionAdmin,
    ]
):
    """API facade for Transaction with permission-based field filtering.

    Automatically selects the appropriate response schema based on:
    - Admin: Can see all fields including audit trail
    - Owner: Can see account and categorization info
    - Public: Can see only basic transaction details

    Usage:
        transaction_api = TransactionAPI()
        data = transaction_api.serialize_with_permissions(
            transaction, current_user
        )
        # Returns dict with fields filtered by permission level
    """

    # Schema configuration
    public_schema = TransactionPublic
    owner_schema = TransactionOwner
    admin_schema = TransactionAdmin

    def _is_owner(self, viewer: Any, resource: Transaction) -> bool:
        """Check if viewer owns the account this transaction belongs to.

        Args:
            viewer: User object with id attribute
            resource: Transaction instance

        Returns:
            True if viewer owns the transaction's account

        Note:
            This is a stub implementation for demonstration purposes.
            In production, implement proper ownership checking:
            - Query the account to get the user_id
            - Compare with viewer.id
            - Consider household membership

            For this example, we return False to demonstrate the
            public/admin distinction without requiring the full
            account relationship to be loaded.
        """
        # TODO: In production, implement proper ownership checking
        # Example implementation when account relationship is available:
        # return resource.account.user_id == viewer.id
        return False
