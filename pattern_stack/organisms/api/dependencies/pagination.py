"""Pagination dependencies for FastAPI."""

from typing import Annotated

from fastapi import Depends, Query

from pattern_stack.atoms.api.pagination import PaginationParams


def get_pagination_params(
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    size: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
) -> PaginationParams:
    """Extract and validate pagination parameters from query parameters.

    This dependency function extracts pagination parameters from FastAPI
    query parameters and validates them using the PaginationParams model.

    Args:
        page: Page number from query parameters (minimum 1)
        size: Page size from query parameters (minimum 1, maximum 100)

    Returns:
        PaginationParams: Validated pagination parameters with offset calculation

    Raises:
        ValidationError: If parameters don't meet validation requirements

    Example:
        @app.get("/users/")
        async def get_users(pagination: PaginationParams = Depends(get_pagination_params)):
            offset = pagination.offset
            limit = pagination.limit
            # Use offset and limit for database queries
    """
    return PaginationParams(page=page, size=size, max_size=100)


# Type alias for dependency injection
PaginationDep = Annotated[PaginationParams, Depends(get_pagination_params)]
