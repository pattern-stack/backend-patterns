"""Numeric validation utilities.

This module provides comprehensive numeric validation functions for integers, floats,
decimals, and other numeric types. All validators are pure functions with clear error
messages and internationalization support.
"""

import math
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Optional, Union

from .string import ValidationError, _format_error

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


NumericType = Union[int, float, Decimal]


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
    value: Any,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is a numeric type."""
    if not is_numeric(value):
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_numeric", custom_messages=messages))


def validate_integer_type(
    value: Any,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is an integer."""
    if not is_integer(value):
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_integer", custom_messages=messages))


def validate_float_type(
    value: Any,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is a float."""
    if not is_float(value):
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_float", custom_messages=messages))


def validate_positive(
    value: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is positive (> 0)."""
    validate_numeric_type(value, custom_messages)
    
    if value <= 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_positive", custom_messages=messages))


def validate_negative(
    value: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is negative (< 0)."""
    validate_numeric_type(value, custom_messages)
    
    if value >= 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_negative", custom_messages=messages))


def validate_non_negative(
    value: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is non-negative (>= 0)."""
    validate_numeric_type(value, custom_messages)
    
    if value < 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_positive", custom_messages=messages))


def validate_non_positive(
    value: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is non-positive (<= 0)."""
    validate_numeric_type(value, custom_messages)
    
    if value > 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_negative", custom_messages=messages))


def validate_zero(
    value: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is exactly zero."""
    validate_numeric_type(value, custom_messages)
    
    if value != 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_zero", custom_messages=messages))


def validate_non_zero(
    value: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is not zero."""
    validate_numeric_type(value, custom_messages)
    
    if value == 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_non_zero", custom_messages=messages))


def validate_min_value(
    value: NumericType,
    min_value: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is at least min_value."""
    validate_numeric_type(value, custom_messages)
    validate_numeric_type(min_value, custom_messages)
    
    if value < min_value:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error("min_value", {"min_value": min_value}, custom_messages=messages)
        )


def validate_max_value(
    value: NumericType,
    max_value: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is at most max_value."""
    validate_numeric_type(value, custom_messages)
    validate_numeric_type(max_value, custom_messages)
    
    if value > max_value:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error("max_value", {"max_value": max_value}, custom_messages=messages)
        )


def validate_range(
    value: NumericType,
    min_value: NumericType,
    max_value: NumericType,
    inclusive_min: bool = True,
    inclusive_max: bool = True,
    custom_messages: Optional[Dict[str, str]] = None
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
                custom_messages=messages
            )
        )


def validate_multiple_of(
    value: NumericType,
    multiple: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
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
            remainder = value % multiple
            is_multiple = abs(remainder) < 1e-10 or abs(remainder - multiple) < 1e-10
        else:
            is_multiple = value % multiple == 0
    
    if not is_multiple:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error("not_multiple_of", {"multiple": multiple}, custom_messages=messages)
        )


def validate_decimal_places(
    value: Union[float, Decimal],
    max_decimals: int,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate maximum number of decimal places."""
    if not isinstance(value, (float, Decimal)):
        validate_numeric_type(value, custom_messages)
    
    if isinstance(value, float):
        # Convert to string to count decimal places
        str_value = f"{value:.15f}".rstrip('0')
        if '.' in str_value:
            decimal_places = len(str_value.split('.')[1])
        else:
            decimal_places = 0
    else:  # Decimal
        # Get the number of decimal places from Decimal
        sign, digits, exponent = value.as_tuple()
        if exponent >= 0:
            decimal_places = 0
        else:
            decimal_places = -exponent
    
    if decimal_places > max_decimals:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "too_many_decimals",
                {"max_decimals": max_decimals},
                custom_messages=messages
            )
        )


def validate_finite(
    value: Union[float, Decimal],
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value is finite (not infinity or NaN)."""
    if isinstance(value, float):
        if not math.isfinite(value):
            messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
            raise ValidationError(_format_error("not_finite", custom_messages=messages))
    elif isinstance(value, Decimal):
        if not value.is_finite():
            messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
            raise ValidationError(_format_error("not_finite", custom_messages=messages))


def safe_decimal_conversion(
    value: Union[str, int, float],
    custom_messages: Optional[Dict[str, str]] = None
) -> Decimal:
    """Safely convert value to Decimal with validation."""
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("invalid_decimal", custom_messages=messages))


def validate_safe_division(
    dividend: NumericType,
    divisor: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that division is safe (divisor is not zero)."""
    validate_numeric_type(dividend, custom_messages)
    validate_numeric_type(divisor, custom_messages)
    
    if divisor == 0:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("division_by_zero", custom_messages=messages))


def validate_integer_conversion(
    value: Union[float, Decimal],
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that float/decimal can be safely converted to integer."""
    validate_numeric_type(value, custom_messages)
    
    if isinstance(value, float):
        if not value.is_integer():
            messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
            raise ValidationError(_format_error("precision_loss", custom_messages=messages))
    elif isinstance(value, Decimal):
        if value % 1 != 0:
            messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
            raise ValidationError(_format_error("precision_loss", custom_messages=messages))


def validate_no_overflow(
    value: NumericType,
    max_safe_value: Optional[NumericType] = None,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that value doesn't cause overflow."""
    validate_numeric_type(value, custom_messages)
    
    if max_safe_value is None:
        # Use system-dependent maximum values
        if isinstance(value, int):
            import sys
            max_safe_value = sys.maxsize
        elif isinstance(value, float):
            max_safe_value = 1.7976931348623157e+308  # sys.float_info.max
        else:  # Decimal
            # Decimal has no inherent maximum, skip check
            return
    
    if abs(value) > max_safe_value:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("overflow", custom_messages=messages))


def validate_precision(
    value: Decimal,
    max_precision: int,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Validate that Decimal doesn't exceed maximum precision."""
    if not isinstance(value, Decimal):
        validate_numeric_type(value, custom_messages)
        return
    
    sign, digits, exponent = value.as_tuple()
    precision = len(digits)
    
    if precision > max_precision:
        messages = {**NUMERIC_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "precision_loss",
                {"max_precision": max_precision},
                custom_messages=messages
            )
        )


# Async versions for consistency
async def validate_numeric_type_async(
    value: Any,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Async version of validate_numeric_type."""
    validate_numeric_type(value, custom_messages)


async def validate_range_async(
    value: NumericType,
    min_value: NumericType,
    max_value: NumericType,
    inclusive_min: bool = True,
    inclusive_max: bool = True,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Async version of validate_range."""
    validate_range(value, min_value, max_value, inclusive_min, inclusive_max, custom_messages)


async def validate_positive_async(
    value: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Async version of validate_positive."""
    validate_positive(value, custom_messages)


async def validate_multiple_of_async(
    value: NumericType,
    multiple: NumericType,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Async version of validate_multiple_of."""
    validate_multiple_of(value, multiple, custom_messages)


async def validate_decimal_places_async(
    value: Union[float, Decimal],
    max_decimals: int,
    custom_messages: Optional[Dict[str, str]] = None
) -> None:
    """Async version of validate_decimal_places."""
    validate_decimal_places(value, max_decimals, custom_messages)