"""User Households API router.

FastAPI router for user-household membership operations including
invitation management and state transitions.
"""

from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel

from examples.finance_tracker.atoms.exceptions import (
    BusinessRuleError,
    NotFoundError,
)
from examples.finance_tracker.features.user_households import (
    UserHouseholdCreate,
    UserHouseholdResponse,
    UserHouseholdService,
    UserHouseholdUpdate,
)
from examples.finance_tracker.organisms.api.dependencies.database import DatabaseSession

router = APIRouter()
service = UserHouseholdService()


# Request models for business operations
class InviteUserRequest(BaseModel):
    """Request to invite a user to a household."""

    user_id: UUID
    household_id: UUID
    role: str
    invited_by: UUID | None = None


class SuspendMemberRequest(BaseModel):
    """Request to suspend a member."""

    reason: str | None = None


# CRUD Endpoints
@router.post("/", response_model=UserHouseholdResponse)
async def create_membership(
    data: UserHouseholdCreate,
    db: DatabaseSession,
) -> UserHouseholdResponse:
    """Create a new user-household membership."""
    return await service.create(db, data)


@router.get("/{membership_id}", response_model=UserHouseholdResponse)
async def get_membership(
    membership_id: UUID,
    db: DatabaseSession,
) -> UserHouseholdResponse:
    """Get a membership by ID."""
    result = await service.get(db, membership_id)
    if not result:
        raise NotFoundError(message="Membership not found")
    return result


@router.put("/{membership_id}", response_model=UserHouseholdResponse)
async def update_membership(
    membership_id: UUID,
    data: UserHouseholdUpdate,
    db: DatabaseSession,
) -> UserHouseholdResponse:
    """Update a membership (role or status)."""
    try:
        return await service.update(db, membership_id, data)
    except ValueError as e:
        if "not found" in str(e).lower():
            raise NotFoundError(message=str(e)) from e
        raise BusinessRuleError(message=str(e)) from e


@router.delete("/{membership_id}")
async def delete_membership(
    membership_id: UUID,
    db: DatabaseSession,
) -> dict[str, bool]:
    """Delete a membership."""
    success = await service.delete(db, membership_id)
    if not success:
        raise NotFoundError(message="Membership not found")
    return {"success": True}


@router.get("/", response_model=list[UserHouseholdResponse])
async def list_memberships(
    db: DatabaseSession,
    offset: int = Query(default=0, ge=0, description="Pagination offset"),
    limit: int = Query(
        default=20, ge=1, le=100, description="Items per page (max 100)"
    ),
) -> list[UserHouseholdResponse]:
    """List memberships with pagination."""
    items, _ = await service.list(db, offset=offset, limit=limit)
    return items


# Business Endpoints
@router.post("/invite", response_model=UserHouseholdResponse)
async def invite_user(
    request: InviteUserRequest,
    db: DatabaseSession,
) -> UserHouseholdResponse:
    """Invite a user to a household."""
    return await service.invite_user_to_household(
        db,
        request.user_id,
        request.household_id,
        request.role,
        request.invited_by,
    )


@router.post("/{membership_id}/accept", response_model=UserHouseholdResponse)
async def accept_invitation(
    membership_id: UUID,
    db: DatabaseSession,
) -> UserHouseholdResponse:
    """Accept a household invitation."""
    try:
        return await service.accept_invitation(db, membership_id)
    except ValueError as e:
        if "not found" in str(e).lower():
            raise NotFoundError(message=str(e)) from e
        raise BusinessRuleError(message=str(e)) from e


@router.post("/{membership_id}/suspend", response_model=UserHouseholdResponse)
async def suspend_member(
    membership_id: UUID,
    request: SuspendMemberRequest,
    db: DatabaseSession,
) -> UserHouseholdResponse:
    """Suspend a household member."""
    try:
        return await service.suspend_member(db, membership_id, request.reason)
    except ValueError as e:
        if "not found" in str(e).lower():
            raise NotFoundError(message=str(e)) from e
        raise BusinessRuleError(message=str(e)) from e


@router.post("/{membership_id}/remove", response_model=UserHouseholdResponse)
async def remove_member(
    membership_id: UUID,
    db: DatabaseSession,
) -> UserHouseholdResponse:
    """Remove a member from household."""
    try:
        return await service.remove_member(db, membership_id)
    except ValueError as e:
        if "not found" in str(e).lower():
            raise NotFoundError(message=str(e)) from e
        raise BusinessRuleError(message=str(e)) from e


@router.get(
    "/households/{household_id}/members", response_model=list[UserHouseholdResponse]
)
async def get_household_members(
    household_id: UUID,
    db: DatabaseSession,
) -> list[UserHouseholdResponse]:
    """Get all members of a household."""
    return await service.get_household_members(db, household_id)


@router.get("/users/{user_id}/households", response_model=list[UserHouseholdResponse])
async def get_user_households(
    user_id: UUID,
    db: DatabaseSession,
) -> list[UserHouseholdResponse]:
    """Get all households for a user."""
    return await service.get_user_households(db, user_id)
