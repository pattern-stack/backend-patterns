"""Categories API router.

FastAPI router for category management operations.
"""

from uuid import UUID

from fastapi import APIRouter, Query

from examples.finance_tracker.atoms.exceptions import NotFoundError
from examples.finance_tracker.features.categories import (
    CategoryCreate,
    CategoryResponse,
    CategoryService,
    CategoryUpdate,
)
from examples.finance_tracker.organisms.api.dependencies.database import DatabaseSession

router = APIRouter()
service = CategoryService()


@router.post("/", response_model=CategoryResponse)
async def create_category(
    data: CategoryCreate,
    db: DatabaseSession,
) -> CategoryResponse:
    """Create a new category."""
    return await service.create(db, data)


@router.get("/{category_id}", response_model=CategoryResponse)
async def get_category(
    category_id: UUID,
    db: DatabaseSession,
) -> CategoryResponse:
    """Get a category by ID."""
    result = await service.get(db, category_id)
    if not result:
        raise NotFoundError(message="Category not found")
    return result


@router.put("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: UUID,
    data: CategoryUpdate,
    db: DatabaseSession,
) -> CategoryResponse:
    """Update a category."""
    result = await service.update(db, category_id, data)
    if not result:
        raise NotFoundError(message="Category not found")
    return result


@router.delete("/{category_id}")
async def delete_category(
    category_id: UUID,
    db: DatabaseSession,
) -> dict[str, bool]:
    """Delete a category."""
    success = await service.delete(db, category_id)
    if not success:
        raise NotFoundError(message="Category not found")
    return {"success": True}


@router.get("/", response_model=list[CategoryResponse])
async def list_categories(
    db: DatabaseSession,
    offset: int = Query(default=0, ge=0, description="Pagination offset"),
    limit: int = Query(
        default=20, ge=1, le=100, description="Items per page (max 100)"
    ),
) -> list[CategoryResponse]:
    """List categories with pagination."""
    items, _ = await service.list(db, offset=offset, limit=limit)
    return items
