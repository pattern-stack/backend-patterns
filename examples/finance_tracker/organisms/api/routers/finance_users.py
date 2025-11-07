"""Finance Users API router.

FastAPI router for finance user management operations.
"""

from uuid import UUID

from fastapi import APIRouter, Query

from examples.finance_tracker.atoms.exceptions import NotFoundError
from examples.finance_tracker.features.finance_users import (
    FinanceUserCreate,
    FinanceUserResponse,
    FinanceUserService,
    FinanceUserUpdate,
)
from examples.finance_tracker.organisms.api.dependencies.database import DatabaseSession

router = APIRouter()
service = FinanceUserService()


@router.post("/", response_model=FinanceUserResponse)
async def create_finance_user(
    data: FinanceUserCreate,
    db: DatabaseSession,
) -> FinanceUserResponse:
    """Create a new finance user."""
    return await service.create(db, data)


@router.get("/{user_id}", response_model=FinanceUserResponse)
async def get_finance_user(
    user_id: UUID,
    db: DatabaseSession,
) -> FinanceUserResponse:
    """Get a finance user by ID."""
    result = await service.get(db, user_id)
    if not result:
        raise NotFoundError(message="Finance user not found")
    return result


@router.put("/{user_id}", response_model=FinanceUserResponse)
async def update_finance_user(
    user_id: UUID,
    data: FinanceUserUpdate,
    db: DatabaseSession,
) -> FinanceUserResponse:
    """Update a finance user."""
    result = await service.update(db, user_id, data)
    if not result:
        raise NotFoundError(message="Finance user not found")
    return result


@router.delete("/{user_id}")
async def delete_finance_user(
    user_id: UUID,
    db: DatabaseSession,
) -> dict[str, bool]:
    """Delete a finance user."""
    success = await service.delete(db, user_id)
    if not success:
        raise NotFoundError(message="Finance user not found")
    return {"success": True}


@router.get("/", response_model=list[FinanceUserResponse])
async def list_finance_users(
    db: DatabaseSession,
    offset: int = Query(default=0, ge=0, description="Pagination offset"),
    limit: int = Query(
        default=20, ge=1, le=100, description="Items per page (max 100)"
    ),
) -> list[FinanceUserResponse]:
    """List finance users with pagination."""
    items, _ = await service.list(db, offset=offset, limit=limit)
    return items
