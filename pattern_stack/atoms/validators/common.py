"""Generic validation functions that can be reused across all schemas."""

import re
from datetime import UTC, datetime
from typing import TypeVar

T = TypeVar("T")


# String Validators
def validate_non_empty_string(v: str) -> str:
    """Validate that a string is not empty after stripping whitespace.

    Args:
        v: The string value to validate

    Returns:
        The stripped string value

    Raises:
        ValueError: If the string is empty after stripping
    """
    v = v.strip()
    if not v:
        raise ValueError("Cannot be empty")
    return v


def validate_string_length(v: str, min_len: int = 1, max_len: int = 255) -> str:
    """Validate that a string length is within specified bounds.

    Args:
        v: The string value to validate
        min_len: Minimum allowed length (default: 1)
        max_len: Maximum allowed length (default: 255)

    Returns:
        The original string value

    Raises:
        ValueError: If the string length is outside the specified bounds
    """
    if len(v) < min_len or len(v) > max_len:
        raise ValueError(f"Length must be between {min_len} and {max_len}")
    return v


def validate_slug(v: str) -> str:
    """Validate that a string is a valid slug format.

    A valid slug contains only lowercase letters, numbers, and hyphens.

    Args:
        v: The string value to validate

    Returns:
        The original string value

    Raises:
        ValueError: If the string is not a valid slug format
    """
    if not re.match(r"^[a-z0-9-]+$", v):
        raise ValueError("Must contain only lowercase letters, numbers, and hyphens")
    return v


def validate_email(v: str) -> str:
    """Validate that a string is a valid email format.

    Args:
        v: The string value to validate

    Returns:
        The email in lowercase

    Raises:
        ValueError: If the string is not a valid email format
    """
    if not re.match(r"^[^@]+@[^@]+\.[^@]+$", v):
        raise ValueError("Invalid email format")
    return v.lower()


# Numeric Validators
def validate_positive(v: float) -> int | float:
    """Validate that a numeric value is positive (greater than 0).

    Args:
        v: The numeric value to validate

    Returns:
        The original numeric value

    Raises:
        ValueError: If the value is not positive
    """
    if v <= 0:
        raise ValueError("Must be positive")
    return v


def validate_non_negative(v: float) -> int | float:
    """Validate that a numeric value is non-negative (greater than or equal to 0).

    Args:
        v: The numeric value to validate

    Returns:
        The original numeric value

    Raises:
        ValueError: If the value is negative
    """
    if v < 0:
        raise ValueError("Cannot be negative")
    return v


def validate_percentage(v: float) -> float:
    """Validate that a float value is a valid percentage (between 0 and 1).

    Args:
        v: The float value to validate

    Returns:
        The original float value

    Raises:
        ValueError: If the value is not between 0 and 1
    """
    if not 0.0 <= v <= 1.0:
        raise ValueError("Must be between 0 and 1")
    return v


def validate_in_range(v: float, min_val: float, max_val: float) -> float:
    """Validate that a float value is within a specified range.

    Args:
        v: The float value to validate
        min_val: Minimum allowed value (inclusive)
        max_val: Maximum allowed value (inclusive)

    Returns:
        The original float value

    Raises:
        ValueError: If the value is outside the specified range
    """
    if not min_val <= v <= max_val:
        raise ValueError(f"Must be between {min_val} and {max_val}")
    return v


# Collection Validators
def validate_non_empty_list(v: list[T]) -> list[T]:
    """Validate that a list is not empty.

    Args:
        v: The list to validate

    Returns:
        The original list

    Raises:
        ValueError: If the list is empty
    """
    if not v:
        raise ValueError("List cannot be empty")
    return v


def validate_unique_items(v: list[T]) -> list[T]:
    """Validate that all items in a list are unique.

    Args:
        v: The list to validate

    Returns:
        The original list

    Raises:
        ValueError: If the list contains duplicate items
    """
    if len(v) != len(set(v)):
        raise ValueError("List must contain unique items")
    return v


def validate_list_length(
    v: list[T], min_len: int = 0, max_len: int | None = None
) -> list[T]:
    """Validate that a list length is within specified bounds.

    Args:
        v: The list to validate
        min_len: Minimum allowed length (default: 0)
        max_len: Maximum allowed length (default: None for no limit)

    Returns:
        The original list

    Raises:
        ValueError: If the list length is outside the specified bounds
    """
    if len(v) < min_len:
        raise ValueError(f"List must have at least {min_len} items")
    if max_len and len(v) > max_len:
        raise ValueError(f"List cannot have more than {max_len} items")
    return v


# Date/Time Validators
def validate_future_date(v: datetime) -> datetime:
    """Validate that a datetime is in the future.

    Args:
        v: The datetime to validate

    Returns:
        The original datetime

    Raises:
        ValueError: If the datetime is not in the future
    """
    # Convert to UTC if timezone-aware, otherwise assume UTC
    v_utc = v.replace(tzinfo=UTC) if v.tzinfo is None else v.astimezone(UTC)

    if v_utc <= datetime.now(UTC):
        raise ValueError("Date must be in the future")
    return v


def validate_past_date(v: datetime) -> datetime:
    """Validate that a datetime is in the past.

    Args:
        v: The datetime to validate

    Returns:
        The original datetime

    Raises:
        ValueError: If the datetime is not in the past
    """
    # Convert to UTC if timezone-aware, otherwise assume UTC
    v_utc = v.replace(tzinfo=UTC) if v.tzinfo is None else v.astimezone(UTC)

    if v_utc > datetime.now(UTC):
        raise ValueError("Date must be in the past")
    return v


def validate_date_range(start: datetime, end: datetime) -> tuple[datetime, datetime]:
    """Validate that start date is before end date.

    Args:
        start: The start datetime
        end: The end datetime

    Returns:
        A tuple of (start, end) datetimes

    Raises:
        ValueError: If start date is not before end date
    """
    if start >= end:
        raise ValueError("Start date must be before end date")
    return start, end
