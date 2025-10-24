"""Numeric validation utilities.

This module provides comprehensive numeric validation functions for integers, floats,
decimals, and other numeric types. All validators are pure functions with clear error
messages and internationalization support.
"""

import math
from decimal import Decimal, InvalidOperation
from typing import Any

from pattern_stack.atoms.validators.string import ValidationError, _format_error

# Numeric error message templates
NUMERIC_ERROR_MESSAGES = {
    "not_numeric": "Value must be a number",
    "not_integer": "Value must be an integer",
    "not_float": "Value must be a floating point number",
    "not_positive": "Value must be positive",
    "not_negative": "Value must be negative",
    "not_zero": "Value must be zero",
    "not_non_zero": "Value must be non-zero",
    "min_value": "Value must be at least {min_value}",
    "max_value": "Value must be no more than {max_value}",
    "not_in_range": "Value must be between {min_value} and {max_value}",
    "not_multiple_of": "Value must be a multiple of {multiple}",
    "too_many_decimals": "Value can have at most {max_decimals} decimal places",
    "invalid_decimal": "Invalid decimal format",
    "division_by_zero": "Division by zero is not allowed",
    "not_finite": "Value must be finite (not infinity or NaN)",
    "precision_loss": "Value would lose precision when converted",
    "overflow": "Value is too large",
    "underflow": "Value is too small",
}


NumericType = int | float | Decimal


def is_numeric(value: Any) -> bool:
    """Check if value is a numeric type."""
    return isinstance(value, (int, float, Decimal))


def is_integer(value: Any) -> bool:
    """Check if value is an integer."""
    return isinstance(value, int) and not isinstance(value, bool)


def is_float(value: Any) -> bool:
    """Check if value is a float."""
    return isinstance(value, float)


def is_decimal(value: Any) -> bool:
    """Check if value is a Decimal."""
    return isinstance(value, Decimal)


def validate_numeric_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is a numeric type."""
    if not is_numeric(value):
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_numeric", custom_messages=messages))


def validate_integer_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is an integer."""
    if not is_integer(value):
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_integer", custom_messages=messages))


def validate_float_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is a float."""
    if not is_float(value):
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_float", custom_messages=messages))


def validate_positive(
    value: NumericType, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is positive (> 0)."""
    validate_numeric_type(value, custom_messages)

    if value <= 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_positive", custom_messages=messages))


def validate_negative(
    value: NumericType, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is negative (< 0)."""
    validate_numeric_type(value, custom_messages)

    if value >= 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_negative", custom_messages=messages))


def validate_non_negative(
    value: NumericType, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is non-negative (>= 0)."""
    validate_numeric_type(value, custom_messages)

    if value < 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_positive", custom_messages=messages))


def validate_non_positive(
    value: NumericType, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is non-positive (<= 0)."""
    validate_numeric_type(value, custom_messages)

    if value > 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_negative", custom_messages=messages))


def validate_zero(
    value: NumericType, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is exactly zero."""
    validate_numeric_type(value, custom_messages)

    if value != 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_zero", custom_messages=messages))


def validate_non_zero(
    value: NumericType, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is not zero."""
    validate_numeric_type(value, custom_messages)

    if value == 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_non_zero", custom_messages=messages))


def validate_min_value(
    value: NumericType,
    min_value: NumericType,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that value is at least min_value."""
    validate_numeric_type(value, custom_messages)
    validate_numeric_type(min_value, custom_messages)

    if value < min_value:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "min_value", {"min_value": min_value}, custom_messages=messages
            )
        )


def validate_max_value(
    value: NumericType,
    max_value: NumericType,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that value is at most max_value."""
    validate_numeric_type(value, custom_messages)
    validate_numeric_type(max_value, custom_messages)

    if value > max_value:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "max_value", {"max_value": max_value}, custom_messages=messages
            )
        )


def validate_range(
    value: NumericType,
    min_value: NumericType,
    max_value: NumericType,
    inclusive_min: bool = True,
    inclusive_max: bool = True,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that value is within a specified range."""
    validate_numeric_type(value, custom_messages)
    validate_numeric_type(min_value, custom_messages)
    validate_numeric_type(max_value, custom_messages)

    if min_value > max_value:
        raise ValueError("min_value cannot be greater than max_value")

    min_check = value >= min_value if inclusive_min else value > min_value
    max_check = value <= max_value if inclusive_max else value < max_value

    if not (min_check and max_check):
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "not_in_range",
                {"min_value": min_value, "max_value": max_value},
                custom_messages=messages,
            )
        )


def validate_multiple_of(
    value: NumericType,
    multiple: NumericType,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that value is a multiple of the given number."""
    validate_numeric_type(value, custom_messages)
    validate_numeric_type(multiple, custom_messages)
    validate_non_zero(multiple, custom_messages)

    if isinstance(value, Decimal) or isinstance(multiple, Decimal):
        # Use Decimal arithmetic for precision
        decimal_value = Decimal(str(value))
        decimal_multiple = Decimal(str(multiple))
        remainder = decimal_value % decimal_multiple
        is_multiple = remainder == 0
    else:
        # For int and float, use modulo with small epsilon for float comparison
        if isinstance(value, float) or isinstance(multiple, float):
            float_remainder = float(value) % float(multiple)
            is_multiple = (
                abs(float_remainder) < 1e-10
                or abs(float_remainder - float(multiple)) < 1e-10
            )
        else:
            is_multiple = int(value) % int(multiple) == 0

    if not is_multiple:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "not_multiple_of", {"multiple": multiple}, custom_messages=messages
            )
        )


def validate_decimal_places(
    value: float | Decimal,
    max_decimals: int,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate maximum number of decimal places."""
    # Type is already constrained to float | Decimal by type hint
    # No need for runtime type check

    if isinstance(value, float):
        # Convert to string to count decimal places
        str_value = f"{value:.15f}".rstrip("0")
        decimal_places = len(str_value.split(".")[1]) if "." in str_value else 0
    else:  # Decimal
        # Get the number of decimal places from Decimal
        _sign, _digits, exponent = value.as_tuple()
        # Cast exponent to int for comparison (it can be 'n', 'N', or 'F' for special values)
        if isinstance(exponent, int):
            decimal_places = 0 if exponent >= 0 else -exponent
        else:
            # Special values like Infinity or NaN
            decimal_places = 0

    if decimal_places > max_decimals:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "too_many_decimals",
                {"max_decimals": max_decimals},
                custom_messages=messages,
            )
        )


def validate_finite(
    value: float | Decimal, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is finite (not infinity or NaN)."""
    if isinstance(value, float):
        if not math.isfinite(value):
            messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
            raise ValidationError(_format_error("not_finite", custom_messages=messages))
    elif isinstance(value, Decimal) and not value.is_finite():
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_finite", custom_messages=messages))


def safe_decimal_conversion(
    value: str | float, custom_messages: dict[str, str] | None = None
) -> Decimal:
    """Safely convert value to Decimal with validation."""
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as e:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error("invalid_decimal", custom_messages=messages)
        ) from e


def validate_safe_division(
    dividend: NumericType,
    divisor: NumericType,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that division is safe (divisor is not zero)."""
    validate_numeric_type(dividend, custom_messages)
    validate_numeric_type(divisor, custom_messages)

    if divisor == 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error("division_by_zero", custom_messages=messages)
        )


def validate_integer_conversion(
    value: float | Decimal, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that float/decimal can be safely converted to integer."""
    validate_numeric_type(value, custom_messages)

    if isinstance(value, float):
        if not value.is_integer():
            messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
            raise ValidationError(
                _format_error("precision_loss", custom_messages=messages)
            )
    elif isinstance(value, Decimal) and value % 1 != 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("precision_loss", custom_messages=messages))


def validate_no_overflow(
    value: NumericType,
    max_safe_value: NumericType | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that value doesn't cause overflow."""
    validate_numeric_type(value, custom_messages)

    if max_safe_value is None:
        # Use system-dependent maximum values
        if isinstance(value, int):
            import sys

            actual_max_value: NumericType = sys.maxsize
        elif isinstance(value, float):
            actual_max_value = 1.7976931348623157e308  # sys.float_info.max
        else:  # Decimal
            # Decimal has no inherent maximum, skip check
            return
    else:
        actual_max_value = max_safe_value

    if abs(value) > actual_max_value:  # type: ignore[operator]
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("overflow", custom_messages=messages))


def validate_precision(
    value: Any, max_precision: int, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that Decimal doesn't exceed maximum precision."""
    # Runtime check for non-Decimal types
    if not isinstance(value, Decimal):
        # Skip validation for non-Decimal types as per test expectations
        return

    _sign, digits, _exponent = value.as_tuple()
    precision = len(digits)

    if precision > max_precision:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "precision_loss",
                {"max_precision": max_precision},
                custom_messages=messages,
            )
        )


# Async versions for consistency
async def validate_numeric_type_async(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Async version of validate_numeric_type."""
    validate_numeric_type(value, custom_messages)


async def validate_range_async(
    value: NumericType,
    min_value: NumericType,
    max_value: NumericType,
    inclusive_min: bool = True,
    inclusive_max: bool = True,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_range."""
    validate_range(
        value, min_value, max_value, inclusive_min, inclusive_max, custom_messages
    )


async def validate_positive_async(
    value: NumericType, custom_messages: dict[str, str] | None = None
) -> None:
    """Async version of validate_positive."""
    validate_positive(value, custom_messages)


async def validate_multiple_of_async(
    value: NumericType,
    multiple: NumericType,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_multiple_of."""
    validate_multiple_of(value, multiple, custom_messages)


async def validate_decimal_places_async(
    value: float | Decimal,
    max_decimals: int,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_decimal_places."""
    validate_decimal_places(value, max_decimals, custom_messages)
