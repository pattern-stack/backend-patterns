"""API pagination utilities."""

import math
from typing import Any, Generic, TypeVar
from urllib.parse import urlencode

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Query  # Keeping for backward compatibility
from sqlalchemy.sql import Select

T = TypeVar("T")


class PaginationParams(BaseModel):
    """Pagination parameters model."""

    page: int = Field(default=1, ge=1, description="Page number (1-based)")
    size: int = Field(default=20, ge=1, description="Items per page")
    max_size: int = Field(default=100, ge=1, description="Maximum items per page")

    @field_validator("size")
    @classmethod
    def validate_size_limit(cls, v: int, info: Any) -> int:
        if info.data:
            max_size = info.data.get("max_size", 100)
            if v > max_size:
                raise ValueError("Size cannot exceed max_size")
        return v

    @property
    def offset(self) -> int:
        """Calculate the offset for database queries."""
        return (self.page - 1) * self.size

    @property
    def limit(self) -> int:
        """Get the limit for database queries."""
        return self.size

    def apply_to_query(self, query: Select[Any]) -> Select[Any]:
        """Apply pagination to SQLAlchemy query.

        This method applies offset and limit to a SQLAlchemy Select statement,
        making it easy to paginate query results without manual offset/limit calls.

        Args:
            query: SQLAlchemy Select statement to paginate

        Returns:
            Modified query with offset and limit applied

        Example:
            >>> params = PaginationParams(page=2, size=20)
            >>> query = select(User).where(User.is_active == True)
            >>> paginated_query = params.apply_to_query(query)
            >>> results = await db.execute(paginated_query)
        """
        return query.offset(self.offset).limit(self.limit)


class PaginationMeta(BaseModel):
    """Pagination metadata model."""

    current_page: int = Field(description="Current page number")
    per_page: int = Field(description="Items per page")
    total_items: int = Field(description="Total number of items")
    total_pages: int = Field(description="Total number of pages")

    @property
    def has_previous(self) -> bool:
        """Check if there is a previous page."""
        return self.current_page > 1

    @property
    def has_next(self) -> bool:
        """Check if there is a next page."""
        return self.current_page < self.total_pages

    @property
    def previous_page(self) -> int | None:
        """Get the previous page number."""
        if self.has_previous:
            return self.current_page - 1
        return None

    @property
    def next_page(self) -> int | None:
        """Get the next page number."""
        if self.has_next:
            return self.current_page + 1
        return None


class PaginationResult(BaseModel, Generic[T]):
    """Pagination result model."""

    items: list[T] = Field(description="List of items for current page")
    meta: PaginationMeta = Field(description="Pagination metadata")


def paginate_query(
    query: Query[Any] | Select[Any],
    params: PaginationParams,
    count_query: Query[Any] | Select[Any] | None = None,
) -> PaginationResult[Any]:
    """Paginate a SQLAlchemy query.

    Args:
        query: SQLAlchemy query to paginate
        params: Pagination parameters
        count_query: Optional separate query for counting (for performance)

    Returns:
        PaginationResult with items and metadata
    """
    # Get total count
    if count_query is not None:
        # Handle different query types for count_query
        if hasattr(count_query, "scalar"):
            total_items = count_query.scalar()
        elif hasattr(count_query, "count"):
            total_items = count_query.count()
        else:
            total_items = 0
    else:
        # Auto-generate count query from main query
        total_items = _get_total_count(query)

    # Calculate total pages
    total_pages = math.ceil(total_items / params.size) if total_items > 0 else 0

    # Get paginated items
    if hasattr(query, "all"):
        # SQLAlchemy Query object
        items = query.offset(params.offset).limit(params.limit).all()
    elif hasattr(query, "session"):
        # SQLAlchemy Select statement
        stmt = query.offset(params.offset).limit(params.limit)
        items = list(query.session.execute(stmt).scalars())
    else:
        # Fallback
        items = []

    # Create metadata
    meta = PaginationMeta(
        current_page=params.page,
        per_page=params.size,
        total_items=total_items,
        total_pages=total_pages,
    )

    return PaginationResult(items=items, meta=meta)


def _get_total_count(query: Query[Any] | Select[Any]) -> int:
    """Get total count from query with proper error handling.

    Args:
        query: SQLAlchemy query to count

    Returns:
        Total count or 0 if count fails
    """
    try:
        # Try SQLAlchemy 2.0+ style first
        if hasattr(query, "statement") and hasattr(query, "session"):
            # Handle both Select and Query types properly
            stmt = query.statement
            count_stmt = _create_count_statement(stmt)
            if count_stmt is not None:
                return query.session.execute(count_stmt).scalar() or 0
        # Fallback for older SQLAlchemy or mock objects
        elif hasattr(query, "count"):
            return int(query.count())
    except (AttributeError, TypeError, ValueError):
        # Log specific exceptions for debugging if needed
        # In production, you might want to add proper logging here
        pass
    except Exception:
        # Catch any other database-related exceptions
        pass

    return 0


def _create_count_statement(stmt: Any) -> Any | None:
    """Create count statement from base statement.

    Args:
        stmt: SQLAlchemy statement

    Returns:
        Count statement or None if creation fails
    """
    try:
        if hasattr(stmt, "alias"):
            return select(func.count()).select_from(stmt.alias())
        if hasattr(stmt, "subquery"):
            # Fallback for queries that don't support alias
            return select(func.count()).select_from(stmt.subquery())
        # Last resort - try to count the original query
        return select(func.count()).select_from(stmt)
    except (AttributeError, TypeError, ValueError):
        return None


def create_pagination_links(
    meta: PaginationMeta, base_url: str, query_params: dict[str, Any] | None = None
) -> dict[str, str]:
    """Create pagination navigation links.

    Args:
        meta: Pagination metadata
        base_url: Base URL for links
        query_params: Additional query parameters to include

    Returns:
        Dictionary of pagination links
    """
    if query_params is None:
        query_params = {}

    links = {}

    # Self link (current page)
    self_params = {**query_params, "page": meta.current_page, "size": meta.per_page}
    links["self"] = f"{base_url}?{urlencode(self_params)}"

    # First page link
    first_params = {**query_params, "page": 1, "size": meta.per_page}
    links["first"] = f"{base_url}?{urlencode(first_params)}"

    # Last page link
    if meta.total_pages > 0:
        last_params = {**query_params, "page": meta.total_pages, "size": meta.per_page}
        links["last"] = f"{base_url}?{urlencode(last_params)}"

    # Previous page link
    if meta.has_previous:
        prev_params = {
            **query_params,
            "page": meta.previous_page,
            "size": meta.per_page,
        }
        links["prev"] = f"{base_url}?{urlencode(prev_params)}"

    # Next page link
    if meta.has_next:
        next_params = {**query_params, "page": meta.next_page, "size": meta.per_page}
        links["next"] = f"{base_url}?{urlencode(next_params)}"

    return links


def get_pagination_info(params: PaginationParams, total_items: int) -> dict[str, Any]:
    """Get comprehensive pagination information.

    Args:
        params: Pagination parameters
        total_items: Total number of items

    Returns:
        Dictionary with pagination information
    """
    total_pages = math.ceil(total_items / params.size) if total_items > 0 else 0

    # Calculate item range for current page
    if total_items == 0:
        start_item = 0
        end_item = 0
    else:
        start_item = params.offset + 1
        end_item = min(params.offset + params.size, total_items)

    return {
        "current_page": params.page,
        "per_page": params.size,
        "total_items": total_items,
        "total_pages": total_pages,
        "has_previous": params.page > 1,
        "has_next": params.page < total_pages,
        "start_item": start_item,
        "end_item": end_item,
    }


def create_paginated_response(
    items: list[Any],
    total: int,
    pagination: PaginationParams,
) -> dict[str, Any]:
    """Create standardized paginated response dictionary.

    This function creates a consistent pagination response format with
    automatic metadata calculation from PaginationParams and total count.

    Args:
        items: List of items for the current page
        total: Total number of items across all pages
        pagination: Pagination parameters used for the query

    Returns:
        Dictionary with standardized structure:
        {
            "data": [...],
            "pagination": {
                "page": 1,
                "size": 20,
                "total": 100,
                "pages": 5
            }
        }

    Example:
        >>> params = PaginationParams(page=1, size=20)
        >>> items = await db.execute(params.apply_to_query(query))
        >>> total = await db.execute(count_query)
        >>> response = create_paginated_response(items, total, params)
        >>> return response
    """
    pages = math.ceil(total / pagination.size) if total > 0 else 0

    return {
        "data": items,
        "pagination": {
            "page": pagination.page,
            "size": pagination.size,
            "total": total,
            "pages": pages,
        },
    }


class PaginationHelper:
    """Helper class for pagination operations."""

    def __init__(self, default_size: int = 20, max_size: int = 100):
        """Initialize pagination helper.

        Args:
            default_size: Default page size
            max_size: Maximum allowed page size
        """
        self.default_size = default_size
        self.max_size = max_size

    def create_params(self, page: int = 1, size: int | None = None) -> PaginationParams:
        """Create pagination parameters with validation.

        Args:
            page: Page number
            size: Page size (uses default if None)

        Returns:
            Validated pagination parameters
        """
        if size is None:
            size = self.default_size

        return PaginationParams(page=page, size=size, max_size=self.max_size)

    def paginate(
        self,
        query: Query[Any] | Select[Any],
        page: int = 1,
        size: int | None = None,
        count_query: Query[Any] | Select[Any] | None = None,
    ) -> PaginationResult[Any]:
        """Convenience method to paginate a query.

        Args:
            query: SQLAlchemy query to paginate
            page: Page number
            size: Page size
            count_query: Optional count query

        Returns:
            Pagination result
        """
        params = self.create_params(page, size)
        return paginate_query(query, params, count_query)


def extract_pagination_params(
    page: int = 1, size: int = 20, max_size: int = 100
) -> PaginationParams:
    """Extract and validate pagination parameters.

    This function is typically used in FastAPI route handlers to extract
    pagination parameters from query parameters.

    Args:
        page: Page number from query parameters
        size: Page size from query parameters
        max_size: Maximum allowed page size

    Returns:
        Validated pagination parameters
    """
    return PaginationParams(page=page, size=size, max_size=max_size)


def calculate_pagination_window(
    current_page: int, total_pages: int, window_size: int = 5
) -> dict[str, Any]:
    """Calculate pagination window for UI display.

    Args:
        current_page: Current page number
        total_pages: Total number of pages
        window_size: Size of the pagination window

    Returns:
        Dictionary with pagination window information
    """
    # Calculate the start and end of the window
    half_window = window_size // 2
    start_page = max(1, current_page - half_window)
    end_page = min(total_pages, current_page + half_window)

    # Adjust if we're near the beginning or end
    if end_page - start_page + 1 < window_size:
        if start_page == 1:
            end_page = min(total_pages, start_page + window_size - 1)
        elif end_page == total_pages:
            start_page = max(1, end_page - window_size + 1)

    return {
        "start_page": start_page,
        "end_page": end_page,
        "pages": list(range(start_page, end_page + 1)),
        "show_first": start_page > 1,
        "show_last": end_page < total_pages,
        "show_prev_ellipsis": start_page > 2,
        "show_next_ellipsis": end_page < total_pages - 1,
    }
