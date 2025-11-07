"""User Accounts API router.

FastAPI router for user-account ownership/permissions operations.
"""

from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel

from examples.finance_tracker.atoms.exceptions import (
    BusinessRuleError,
    NotFoundError,
)
from examples.finance_tracker.features.user_accounts import (
    UserAccountCreate,
    UserAccountResponse,
    UserAccountService,
    UserAccountUpdate,
)
from examples.finance_tracker.organisms.api.dependencies.database import DatabaseSession

router = APIRouter()
service = UserAccountService()


# Request models for business operations
class LinkUserRequest(BaseModel):
    """Request to link a user to an account."""

    user_id: UUID
    account_id: UUID
    can_view: bool = True
    can_write: bool = False


class UpdatePermissionsRequest(BaseModel):
    """Request to update user permissions for an account."""

    can_view: bool | None = None
    can_write: bool | None = None


# CRUD Endpoints
@router.post("/", response_model=UserAccountResponse)
async def create_user_account(
    data: UserAccountCreate,
    db: DatabaseSession,
) -> UserAccountResponse:
    """Create a new user-account link."""
    return await service.create(db, data)


@router.get("/{link_id}", response_model=UserAccountResponse)
async def get_user_account(
    link_id: UUID,
    db: DatabaseSession,
) -> UserAccountResponse:
    """Get a user-account link by ID."""
    result = await service.get(db, link_id)
    if not result:
        raise NotFoundError(message="User-account link not found")
    return result


@router.put("/{link_id}", response_model=UserAccountResponse)
async def update_user_account(
    link_id: UUID,
    data: UserAccountUpdate,
    db: DatabaseSession,
) -> UserAccountResponse:
    """Update a user-account link."""
    result = await service.update(db, link_id, data)
    if not result:
        raise NotFoundError(message="User-account link not found")
    return result


@router.delete("/{link_id}")
async def delete_user_account(
    link_id: UUID,
    db: DatabaseSession,
) -> dict[str, bool]:
    """Delete a user-account link."""
    success = await service.delete(db, link_id)
    if not success:
        raise NotFoundError(message="User-account link not found")
    return {"success": True}


@router.get("/", response_model=list[UserAccountResponse])
async def list_user_accounts(
    db: DatabaseSession,
    offset: int = Query(default=0, ge=0, description="Pagination offset"),
    limit: int = Query(
        default=20, ge=1, le=100, description="Items per page (max 100)"
    ),
) -> list[UserAccountResponse]:
    """List user-account links with pagination."""
    items, _ = await service.list(db, offset=offset, limit=limit)
    return items


# Business Endpoints
@router.post("/link", response_model=UserAccountResponse)
async def link_user_to_account(
    request: LinkUserRequest,
    db: DatabaseSession,
) -> UserAccountResponse:
    """Link a user to an account with permissions."""
    return await service.link_user_to_account(
        db,
        request.user_id,
        request.account_id,
        request.can_view,
        request.can_write,
    )


@router.put("/{link_id}/permissions", response_model=UserAccountResponse)
async def update_permissions(
    link_id: UUID,
    request: UpdatePermissionsRequest,
    db: DatabaseSession,
) -> UserAccountResponse:
    """Update user permissions for an account."""
    try:
        return await service.update_permissions(
            db, link_id, request.can_view, request.can_write
        )
    except ValueError as e:
        if "not found" in str(e).lower():
            raise NotFoundError(message=str(e)) from e
        raise BusinessRuleError(message=str(e)) from e


@router.get("/accounts/{account_id}/users", response_model=list[UserAccountResponse])
async def get_account_users(
    account_id: UUID,
    db: DatabaseSession,
) -> list[UserAccountResponse]:
    """Get all users with access to an account."""
    return await service.get_account_owners(db, account_id)


@router.get("/users/{user_id}/accounts", response_model=list[UserAccountResponse])
async def get_user_accounts(
    user_id: UUID,
    db: DatabaseSession,
) -> list[UserAccountResponse]:
    """Get all accounts accessible to a user."""
    return await service.get_user_accounts(db, user_id)
