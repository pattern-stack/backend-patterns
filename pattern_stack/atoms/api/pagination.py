"""Pagination utilities for API endpoints.

This module provides utilities for handling pagination in API endpoints,
including parameter validation and query modification.

Example usage:
    >>> from pattern_stack.atoms.api.pagination import PaginationParams, paginate_query

    >>> # Create pagination parameters
    >>> params = PaginationParams(page=2, page_size=20)
    >>> params.offset  # 20

    >>> # Apply pagination to a query
    >>> paginated = paginate_query(query, params)
"""

from typing import Any, TypeVar

from sqlalchemy.orm import Query as ORMQuery
from sqlalchemy.sql import Select

QueryType = TypeVar("QueryType", Select[Any], ORMQuery[Any], Any)


class PaginationParams:
    """Pagination parameters for API requests.

    Handles page-based pagination with validation and
    offset/limit calculation.

    Attributes:
        page: Current page number (1-based)
        page_size: Number of items per page
        offset: Calculated offset for database queries
        limit: Alias for page_size
    """

    def __init__(self, page: int = 1, page_size: int = 20) -> None:
        """Initialize pagination parameters.

        Args:
            page: Page number (must be >= 1)
            page_size: Items per page (must be 1-100)

        Raises:
            ValueError: If page or page_size are invalid
        """
        if page < 1:
            raise ValueError("Page must be >= 1")
        if page_size < 1:
            raise ValueError("Page size must be >= 1")
        if page_size > 100:
            raise ValueError("Page size must be <= 100")

        self.page = page
        self.page_size = page_size

    @property
    def offset(self) -> int:
        """Calculate offset for database queries."""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        """Get limit (alias for page_size)."""
        return self.page_size

    def to_dict(self) -> dict[str, int]:
        """Convert to dictionary representation.

        Returns:
            Dictionary with page, page_size, offset, and limit
        """
        return {
            "page": self.page,
            "page_size": self.page_size,
            "offset": self.offset,
            "limit": self.limit,
        }


def paginate_query(query: QueryType, params: PaginationParams) -> QueryType:
    """Apply pagination to a database query.

    Works with both SQLAlchemy Core select() and ORM Query objects.

    Args:
        query: The query to paginate
        params: Pagination parameters

    Returns:
        The query with offset and limit applied

    Example:
        >>> query = select(User).where(User.active == True)
        >>> params = PaginationParams(page=2, page_size=10)
        >>> paginated = paginate_query(query, params)
    """
    return query.offset(params.offset).limit(params.limit)
