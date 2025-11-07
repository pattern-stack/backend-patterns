"""Accounts API router.

FastAPI router for account management operations.
"""

from uuid import UUID

from fastapi import APIRouter, Query

from examples.finance_tracker.atoms.exceptions import NotFoundError
from examples.finance_tracker.features.accounts import (
    AccountCreate,
    AccountResponse,
    AccountService,
    AccountUpdate,
)
from examples.finance_tracker.organisms.api.dependencies.database import DatabaseSession

router = APIRouter()
service = AccountService()


@router.post("/", response_model=AccountResponse)
async def create_account(
    data: AccountCreate,
    db: DatabaseSession,
) -> AccountResponse:
    """Create a new account."""
    return await service.create(db, data)


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: UUID,
    db: DatabaseSession,
) -> AccountResponse:
    """Get an account by ID."""
    result = await service.get(db, account_id)
    if not result:
        raise NotFoundError(message="Account not found")
    return result


@router.put("/{account_id}", response_model=AccountResponse)
async def update_account(
    account_id: UUID,
    data: AccountUpdate,
    db: DatabaseSession,
) -> AccountResponse:
    """Update an account."""
    result = await service.update(db, account_id, data)
    if not result:
        raise NotFoundError(message="Account not found")
    return result


@router.delete("/{account_id}")
async def delete_account(
    account_id: UUID,
    db: DatabaseSession,
) -> dict[str, bool]:
    """Delete an account."""
    success = await service.delete(db, account_id)
    if not success:
        raise NotFoundError(message="Account not found")
    return {"success": True}


@router.get("/", response_model=list[AccountResponse])
async def list_accounts(
    db: DatabaseSession,
    offset: int = Query(default=0, ge=0, description="Pagination offset"),
    limit: int = Query(
        default=20, ge=1, le=100, description="Items per page (max 100)"
    ),
) -> list[AccountResponse]:
    """List accounts with pagination."""
    items, _ = await service.list(db, offset=offset, limit=limit)
    return items
