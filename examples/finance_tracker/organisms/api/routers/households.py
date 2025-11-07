"""Households API router.

FastAPI router for household management operations.
"""

from uuid import UUID

from fastapi import APIRouter, Query

from examples.finance_tracker.atoms.exceptions import NotFoundError
from examples.finance_tracker.features.households import (
    HouseholdCreate,
    HouseholdResponse,
    HouseholdService,
    HouseholdUpdate,
)
from examples.finance_tracker.organisms.api.dependencies.database import DatabaseSession

router = APIRouter()
service = HouseholdService()


@router.post("/", response_model=HouseholdResponse)
async def create_household(
    data: HouseholdCreate,
    db: DatabaseSession,
) -> HouseholdResponse:
    """Create a new household."""
    return await service.create(db, data)


@router.get("/{household_id}", response_model=HouseholdResponse)
async def get_household(
    household_id: UUID,
    db: DatabaseSession,
) -> HouseholdResponse:
    """Get a household by ID."""
    result = await service.get(db, household_id)
    if not result:
        raise NotFoundError(message="Household not found")
    return result


@router.put("/{household_id}", response_model=HouseholdResponse)
async def update_household(
    household_id: UUID,
    data: HouseholdUpdate,
    db: DatabaseSession,
) -> HouseholdResponse:
    """Update a household."""
    result = await service.update(db, household_id, data)
    if not result:
        raise NotFoundError(message="Household not found")
    return result


@router.delete("/{household_id}")
async def delete_household(
    household_id: UUID,
    db: DatabaseSession,
) -> dict[str, bool]:
    """Delete a household."""
    success = await service.delete(db, household_id)
    if not success:
        raise NotFoundError(message="Household not found")
    return {"success": True}


@router.get("/", response_model=list[HouseholdResponse])
async def list_households(
    db: DatabaseSession,
    offset: int = Query(default=0, ge=0, description="Pagination offset"),
    limit: int = Query(
        default=20, ge=1, le=100, description="Items per page (max 100)"
    ),
) -> list[HouseholdResponse]:
    """List households with pagination."""
    items, _ = await service.list(db, offset=offset, limit=limit)
    return items
