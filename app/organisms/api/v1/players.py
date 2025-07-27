"""Player HTTP endpoints for API v1.

This module implements REST endpoints for player management as thin HTTP adapters
over the PlayerAPI facade from the molecules layer.

All business logic, permissions, and field filtering are handled by PlayerAPI.
These endpoints focus solely on HTTP concerns: request/response mapping,
status codes, and OpenAPI documentation.
"""

from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.atoms.api.pagination import PaginationParams
from app.atoms.api.responses import PaginatedResponse
from app.atoms.exceptions import NotFoundError, PermissionError, ValidationError
from app.features.players.schemas.enums import Position
from app.features.players.schemas.input import PlayerCreate, PlayerFilter, PlayerUpdate
from app.features.users.models import User
from app.molecules.auth.dependencies import MockUser, UserRole
from app.molecules.players.import_workflow import player_import_workflow
from app.molecules.players.player_api import player_api
from app.organisms.api.deps import (
    RequireRole,
    get_current_user_optional,
    get_db,
)

router = APIRouter(prefix="/players", tags=["players"])


def _get_guest_user() -> MockUser:
    """Create a guest user for unauthenticated access.

    Returns:
        MockUser instance with guest role
    """
    guest_user = User(
        id=0,
        email="guest@fantasyhoops.com",
        username="guest",
        hashed_password="not_applicable",
        full_name="Guest User",
        is_active=True,
    )
    return MockUser(guest_user, role=UserRole.GUEST)


@router.post(
    "/",
    response_model=dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new player",
    description="Create a new player. Requires Manager or Admin role.",
    responses={
        201: {"description": "Player created successfully"},
        403: {"description": "Insufficient permissions"},
        422: {"description": "Validation error"},
    },
)
async def create_player(
    player_data: PlayerCreate,
    db: AsyncSession = Depends(get_db),
    current_user: MockUser = Depends(RequireRole(UserRole.MANAGER)),
) -> dict[str, Any]:
    """Create a new player.

    Args:
        player_data: Player creation data
        db: Database session
        current_user: Authenticated user with Manager or Admin role

    Returns:
        Created player with filtered fields based on user role

    Raises:
        HTTPException: 403 if user lacks permissions, 422 for validation errors
    """
    return await player_api.create_player(db, player_data, current_user)


@router.get(
    "/{player_id}",
    response_model=dict[str, Any],
    summary="Get player by ID",
    description="Retrieve a player by their ID. Field visibility depends on user role.",
    responses={
        200: {"description": "Player found"},
        404: {"description": "Player not found"},
    },
)
async def get_player(
    player_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: MockUser | None = Depends(get_current_user_optional),
) -> dict[str, Any]:
    """Get player by ID.

    Args:
        player_id: Player ID
        db: Database session
        current_user: Optional authenticated user

    Returns:
        Player details with fields filtered based on user role

    Raises:
        HTTPException: 404 if player not found
    """
    # Create guest user if not authenticated
    if current_user is None:
        current_user = _get_guest_user()

    try:
        return await player_api.get_player(db, player_id, current_user)
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.get(
    "/",
    response_model=dict[str, Any],
    summary="List players",
    description="List players with optional filtering and pagination. Field visibility depends on user role.",
    responses={
        200: {
            "description": "Players found",
            "content": {
                "application/json": {
                    "example": {
                        "items": [{"id": 1, "name": "LeBron James", "team": "LAL"}],
                        "total": 100,
                        "page": 1,
                        "page_size": 20,
                        "total_pages": 5,
                        "has_next": True,
                        "has_prev": False,
                    }
                }
            },
        },
        422: {"description": "Invalid filter parameters"},
    },
)
async def list_players(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    team: str | None = Query(None, description="Filter by team abbreviation"),
    position: Position | None = Query(None, description="Filter by position"),
    is_active: bool | None = Query(None, description="Filter by active status"),
    search: str | None = Query(None, description="Search in player names"),
    db: AsyncSession = Depends(get_db),
    current_user: MockUser | None = Depends(get_current_user_optional),
) -> dict[str, Any]:
    """List players with filtering and pagination.

    Args:
        page: Page number (1-based)
        page_size: Number of items per page
        team: Optional team filter
        position: Optional position filter
        is_active: Optional active status filter
        search: Optional search string for player names
        db: Database session
        current_user: Optional authenticated user

    Returns:
        Paginated list of players with fields filtered based on user role
    """
    # Create guest user if not authenticated
    if current_user is None:
        current_user = _get_guest_user()

    # Build filter
    filters = PlayerFilter(
        team=team,
        positions=[position] if position else None,
        is_active=is_active,
        search=search,
    )

    # Create pagination params
    pagination = PaginationParams(page=page, page_size=page_size)

    # Get paginated results
    result = await player_api.search_players(db, filters, current_user, pagination)

    # Type narrowing - we know it's PaginatedResponse when pagination is provided
    if isinstance(result, PaginatedResponse):
        return result.to_dict()
    # This shouldn't happen with our current implementation
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Unexpected response type",
    )


@router.put(
    "/{player_id}",
    response_model=dict[str, Any],
    summary="Update player",
    description="Update an existing player. Requires Manager or Admin role.",
    responses={
        200: {"description": "Player updated successfully"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "Player not found"},
        422: {"description": "Validation error"},
    },
)
async def update_player(
    player_id: int,
    update_data: PlayerUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: MockUser = Depends(RequireRole(UserRole.MANAGER)),
) -> dict[str, Any]:
    """Update a player.

    Args:
        player_id: Player ID
        update_data: Fields to update
        db: Database session
        current_user: Authenticated user with Manager or Admin role

    Returns:
        Updated player with filtered fields based on user role

    Raises:
        HTTPException: 403 if insufficient permissions, 404 if player not found
    """
    try:
        return await player_api.update_player(db, player_id, update_data, current_user)
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.delete(
    "/{player_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deactivate player",
    description="Deactivate a player (soft delete). Requires Admin role.",
    responses={
        204: {"description": "Player deactivated successfully"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "Player not found"},
    },
)
async def deactivate_player(
    player_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: MockUser = Depends(RequireRole(UserRole.ADMIN)),
) -> None:
    """Deactivate a player.

    Args:
        player_id: Player ID
        db: Database session
        current_user: Authenticated user with Admin role

    Raises:
        HTTPException: 403 if insufficient permissions, 404 if player not found
    """
    try:
        await player_api.deactivate_player(db, player_id, current_user)
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.post(
    "/import",
    response_model=dict[str, Any],
    status_code=status.HTTP_202_ACCEPTED,
    summary="Bulk import players",
    description="Import multiple players from a CSV file. Requires Admin role.",
    responses={
        202: {"description": "Import accepted and processing"},
        403: {"description": "Insufficient permissions"},
        422: {"description": "Invalid CSV format"},
    },
)
async def bulk_import_players(
    file: UploadFile = File(..., description="CSV file with player data"),
    db: AsyncSession = Depends(get_db),
    current_user: MockUser = Depends(RequireRole(UserRole.ADMIN)),
) -> dict[str, Any]:
    """Bulk import players from CSV.

    Args:
        file: CSV file upload
        db: Database session
        current_user: Authenticated user with Admin role

    Returns:
        Import summary with success/error counts

    Raises:
        HTTPException: 403 if insufficient permissions, 422 for CSV errors
    """
    # Validate file type
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="File must be a CSV",
        )

    try:
        # Read file content
        content = await file.read()
        csv_content = content.decode("utf-8")

        # Run import workflow
        result = await player_import_workflow.import_from_csv(
            db, csv_content, current_user
        )

        return {
            "status": "accepted",
            "message": "Import processing completed",
            "summary": {
                "total_rows": result["total_rows"],
                "successful": result["successful"],
                "failed": result["failed"],
                "errors": result["errors"][:10],  # Limit errors in response
            },
        }

    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"CSV validation error: {e}",
        ) from e
    except PermissionError as e:
        # This shouldn't happen as we check role in dependency
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Import failed: {e}",
        ) from e


@router.get(
    "/nba/{nba_player_id}",
    response_model=dict[str, Any],
    summary="Get player by NBA ID",
    description="Retrieve a player by their NBA player ID. Field visibility depends on user role.",
    responses={
        200: {"description": "Player found"},
        404: {"description": "Player not found"},
    },
)
async def get_player_by_nba_id(
    nba_player_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: MockUser | None = Depends(get_current_user_optional),
) -> dict[str, Any]:
    """Get player by NBA ID.

    Args:
        nba_player_id: NBA player ID
        db: Database session
        current_user: Optional authenticated user

    Returns:
        Player details with fields filtered based on user role

    Raises:
        HTTPException: 404 if player not found
    """
    # Create guest user if not authenticated
    if current_user is None:
        current_user = _get_guest_user()

    try:
        return await player_api.get_player_by_nba_id(db, nba_player_id, current_user)
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e

