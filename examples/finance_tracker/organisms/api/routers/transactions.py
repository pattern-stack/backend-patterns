"""Transactions API router.

FastAPI router for transaction management operations including
business endpoints for categorization and user assignment.
"""

from datetime import date
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from examples.finance_tracker.atoms.exceptions import (
    BusinessRuleError,
    NotFoundError,
)
from examples.finance_tracker.features.transactions import (
    TransactionCreate,
    TransactionResponse,
    TransactionService,
    TransactionUpdate,
)
from examples.finance_tracker.molecules.apis import TransactionAPI
from pattern_stack.organisms.api.dependencies import create_api_dependency
from pattern_stack.organisms.api.dependencies.database import DatabaseSession

router = APIRouter()
service = TransactionService()

# Create API facade dependency for permission-based field filtering
get_transaction_api = create_api_dependency(TransactionAPI)


# Request models for business operations
class AssignCategoryRequest(BaseModel):
    """Request to assign a subcategory to a transaction."""

    subcategory_id: UUID


class AssignUsersRequest(BaseModel):
    """Request to assign users to a transaction."""

    user_ids: list[UUID]


# CRUD Endpoints
@router.post("/", response_model=TransactionResponse)
async def create_transaction(
    data: TransactionCreate,
    db: DatabaseSession,
) -> TransactionResponse:
    """Create a new transaction (import)."""
    return await service.import_transaction(db, data)


@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: UUID,
    db: DatabaseSession,
) -> TransactionResponse:
    """Get a transaction by ID."""
    result = await service.get(db, transaction_id)
    if not result:
        raise NotFoundError(message="Transaction not found")
    return result


@router.put("/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(
    transaction_id: UUID,
    data: TransactionUpdate,
    db: DatabaseSession,
) -> TransactionResponse:
    """Update a transaction."""
    result = await service.update(db, transaction_id, data)
    if not result:
        raise NotFoundError(message="Transaction not found")
    return result


@router.delete("/{transaction_id}")
async def delete_transaction(
    transaction_id: UUID,
    db: DatabaseSession,
) -> dict[str, bool]:
    """Delete a transaction."""
    success = await service.delete(db, transaction_id)
    if not success:
        raise NotFoundError(message="Transaction not found")
    return {"success": True}


@router.get("/", response_model=list[TransactionResponse])
async def list_transactions(
    db: DatabaseSession,
    offset: int = Query(default=0, ge=0, description="Pagination offset"),
    limit: int = Query(
        default=20, ge=1, le=100, description="Items per page (max 100)"
    ),
) -> list[TransactionResponse]:
    """List transactions with pagination."""
    items, _ = await service.list(db, offset=offset, limit=limit)
    return items


# Business Endpoints
@router.post("/{transaction_id}/categorize", response_model=TransactionResponse)
async def assign_category(
    transaction_id: UUID,
    request: AssignCategoryRequest,
    db: DatabaseSession,
) -> TransactionResponse:
    """Assign a subcategory to a transaction."""
    try:
        return await service.assign_subcategory(
            db, transaction_id, request.subcategory_id
        )
    except ValueError as e:
        if "not found" in str(e).lower():
            raise NotFoundError(message=str(e)) from e
        raise BusinessRuleError(message=str(e)) from e


@router.post("/{transaction_id}/assign-users", response_model=TransactionResponse)
async def assign_users(
    transaction_id: UUID,
    request: AssignUsersRequest,
    db: DatabaseSession,
) -> TransactionResponse:
    """Assign users to a transaction."""
    try:
        return await service.assign_users(db, transaction_id, request.user_ids)
    except ValueError as e:
        if "not found" in str(e).lower():
            raise NotFoundError(message=str(e)) from e
        raise BusinessRuleError(message=str(e)) from e


@router.post("/{transaction_id}/activate", response_model=TransactionResponse)
async def activate_transaction(
    transaction_id: UUID,
    db: DatabaseSession,
) -> TransactionResponse:
    """Activate a transaction (requires subcategory to be assigned)."""
    try:
        return await service.activate(db, transaction_id)
    except ValueError as e:
        if "not found" in str(e).lower():
            raise NotFoundError(message=str(e)) from e
        raise BusinessRuleError(message=str(e)) from e


@router.get("/pending/", response_model=list[TransactionResponse])
async def get_pending_transactions(
    db: DatabaseSession,
    account_id: UUID | None = Query(None, description="Filter by account ID"),
) -> list[TransactionResponse]:
    """Get pending transactions that need attention."""
    return await service.get_pending(db, account_id)


@router.get("/by-account/{account_id}", response_model=list[TransactionResponse])
async def get_account_transactions(
    account_id: UUID,
    db: DatabaseSession,
    start_date: date | None = Query(None, description="Start date filter"),
    end_date: date | None = Query(None, description="End date filter"),
) -> list[TransactionResponse]:
    """Get transactions for a specific account with optional date filtering."""
    return await service.get_by_account(db, account_id, start_date, end_date)


# API Facade Pattern Demonstration
@router.get("/{transaction_id}/with-permissions", response_model=dict[str, Any])
async def get_transaction_with_permissions(
    transaction_id: UUID,
    db: DatabaseSession,
    transaction_api: TransactionAPI = Depends(get_transaction_api),
) -> dict[str, Any]:
    """Get transaction with permission-based field filtering.

    **Demonstrates API Facade Pattern**

    This endpoint shows how the API facade pattern automatically filters
    response fields based on viewer permissions:

    - Public users: See basic transaction info only (id, amount, date, description)
    - Account owners: See account context and categorization
    - Admins: See full audit trail (created_at, updated_at)

    For demonstration purposes, this endpoint uses a stub user. In production:
    - Add authentication (current_user dependency)
    - Implement proper ownership checking in TransactionAPI._is_owner()
    - Use real permission roles

    Returns:
        dict: Transaction data with fields filtered by permission level
    """
    transaction = await service.get(db, transaction_id)

    if not transaction:
        raise NotFoundError(message="Transaction not found")

    # TODO: Replace with real current_user from authentication
    # For demonstration, create stub users with different permission levels

    class StubUser:
        """Stub user for API facade demonstration."""

        id: UUID | None = None
        is_superuser: bool = False

    # By default, demonstrate public view
    # Change is_superuser to True to see admin view
    stub_user = StubUser()

    return transaction_api.serialize_with_permissions(transaction, stub_user)
