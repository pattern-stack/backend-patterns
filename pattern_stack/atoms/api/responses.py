"""API response wrapper classes.

This module provides standardized response structures for API endpoints,
including pagination support, error responses, and success responses.

Example usage:
    >>> from pattern_stack.atoms.api.responses import PaginatedResponse, SuccessResponse

    >>> # Paginated response
    >>> users = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
    >>> response = PaginatedResponse(items=users, total=10, page=1, page_size=2)
    >>> response.has_next  # True

    >>> # Success response
    >>> success = SuccessResponse(data={"id": 1}, message="User created")
"""

from typing import Any, Generic, TypeVar

T = TypeVar("T")


class PaginatedResponse(Generic[T]):
    """Generic paginated response wrapper.

    Provides a consistent structure for paginated API responses with
    calculated pagination metadata.

    Attributes:
        items: List of items for the current page
        total: Total number of items across all pages
        page: Current page number (1-based)
        page_size: Number of items per page
        total_pages: Calculated total number of pages
        has_next: Whether there is a next page
        has_prev: Whether there is a previous page
    """

    def __init__(self, items: list[T], total: int, page: int, page_size: int) -> None:
        """Initialize paginated response.

        Args:
            items: Items for the current page
            total: Total count of items
            page: Current page number (1-based)
            page_size: Items per page
        """
        self.items = items
        self.total = total
        self.page = page
        self.page_size = page_size

    @property
    def total_pages(self) -> int:
        """Calculate total number of pages."""
        if self.total == 0:
            return 0
        return (self.total + self.page_size - 1) // self.page_size

    @property
    def has_next(self) -> bool:
        """Check if there is a next page."""
        return self.page < self.total_pages

    @property
    def has_prev(self) -> bool:
        """Check if there is a previous page."""
        return self.page > 1

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization.

        Returns:
            Dictionary representation of the paginated response
        """
        return {
            "items": self.items,
            "total": self.total,
            "page": self.page,
            "page_size": self.page_size,
            "total_pages": self.total_pages,
            "has_next": self.has_next,
            "has_prev": self.has_prev,
        }


class ErrorResponse:
    """Standard error response structure.

    Provides a consistent format for API error responses with
    error codes and optional details.

    Attributes:
        message: Human-readable error message
        code: Machine-readable error code
        details: Optional additional error details
    """

    def __init__(
        self, message: str, code: str, details: dict[str, Any] | None = None
    ) -> None:
        """Initialize error response.

        Args:
            message: Error message
            code: Error code
            details: Optional error details
        """
        self.message = message
        self.code = code
        self.details = details

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization.

        Returns:
            Dictionary representation of the error response
        """
        response_dict: dict[str, Any] = {
            "message": self.message,
            "code": self.code,
        }
        if self.details is not None:
            response_dict["details"] = self.details
        return response_dict


class SuccessResponse(Generic[T]):
    """Standard success response structure.

    Provides a consistent format for successful API responses
    with data and optional success message.

    Attributes:
        data: Response data of generic type T
        message: Success message (defaults to "Success")
    """

    def __init__(self, data: T, message: str = "Success") -> None:
        """Initialize success response.

        Args:
            data: Response data
            message: Success message
        """
        self.data = data
        self.message = message

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization.

        Returns:
            Dictionary representation of the success response
        """
        return {
            "data": self.data,
            "message": self.message,
        }
