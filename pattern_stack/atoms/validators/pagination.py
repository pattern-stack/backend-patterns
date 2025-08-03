"""Validation functions for pagination parameters.

This module provides validation utilities for pagination parameters
used in API endpoints.

Example usage:
    >>> from pattern_stack.atoms.validators.pagination import validate_pagination_params

    >>> # Validate pagination parameters
    >>> params = validate_pagination_params(page="2", page_size="30")
    >>> params  # {"page": 2, "page_size": 30}
"""

from typing import Any

# Constants
MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 20


def validate_page(page: int | str | Any) -> int:
    """Validate and convert page number.

    Args:
        page: Page number to validate

    Returns:
        Valid page number as integer

    Raises:
        ValueError: If page is not a valid positive integer
    """
    try:
        # Handle string input
        if isinstance(page, str):
            page = page.strip()
            if not page:
                raise ValueError("Page must be a valid integer")

        # Check for float type
        if isinstance(page, float):
            raise ValueError("Page must be a valid integer")

        page_int = int(page)

        if page_int < 1:
            raise ValueError("Page must be a positive integer")

        return page_int
    except (TypeError, ValueError) as e:
        if "positive integer" in str(e) or "valid integer" in str(e):
            raise
        raise ValueError("Page must be a valid integer") from None


def validate_page_size(page_size: int | str | Any) -> int:
    """Validate and convert page size.

    Args:
        page_size: Page size to validate

    Returns:
        Valid page size as integer

    Raises:
        ValueError: If page_size is not valid (1-100)
    """
    try:
        # Handle string input
        if isinstance(page_size, str):
            page_size = page_size.strip()
            if not page_size:
                raise ValueError("Page size must be a valid integer")

        # Check for float type
        if isinstance(page_size, float):
            raise ValueError("Page size must be a valid integer")

        size_int = int(page_size)

        if size_int < 1 or size_int > MAX_PAGE_SIZE:
            raise ValueError(f"Page size must be between 1 and {MAX_PAGE_SIZE}")

        return size_int
    except (TypeError, ValueError) as e:
        if "between 1 and" in str(e) or "valid integer" in str(e):
            raise
        raise ValueError("Page size must be a valid integer") from None


def validate_pagination_params(
    page: int | str | None = None, page_size: int | str | None = None
) -> dict[str, int]:
    """Validate and normalize pagination parameters.

    Args:
        page: Page number (defaults to 1)
        page_size: Items per page (defaults to DEFAULT_PAGE_SIZE)

    Returns:
        Dictionary with validated page and page_size

    Raises:
        ValueError: If parameters are invalid

    Example:
        >>> validate_pagination_params(page="2", page_size="30")
        {"page": 2, "page_size": 30}

        >>> validate_pagination_params()  # Use defaults
        {"page": 1, "page_size": 20}
    """
    # Handle None or empty string as defaults
    if page is None or page == "":
        page = 1
    if page_size is None or page_size == "":
        page_size = DEFAULT_PAGE_SIZE

    # Validate and convert
    validated_page = validate_page(page)
    validated_size = validate_page_size(page_size)

    return {
        "page": validated_page,
        "page_size": validated_size,
    }
