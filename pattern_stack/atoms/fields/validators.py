"""Field value validation utilities for extensible fields.

This module provides validation and coercion functions for custom field values.
Each field type has a corresponding validator that:
- Validates the value matches the expected type
- Coerces values to the correct format when possible
- Raises FieldValidationError with descriptive messages on failure

Example:
    >>> from pattern_stack.atoms.fields.validators import validate_field_value
    >>> from pattern_stack.atoms.fields.types import FieldType
    >>>
    >>> # Validate a text field
    >>> result = validate_field_value("name", "Acme Corp", FieldType.TEXT)
    >>> assert result == "Acme Corp"
    >>>
    >>> # Validate with constraints
    >>> result = validate_field_value(
    ...     "region",
    ...     "West",
    ...     FieldType.SELECT,
    ...     choices=["West", "East", "Central"]
    ... )
"""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse
from uuid import UUID

from pattern_stack.atoms.fields.types import FieldType

if TYPE_CHECKING:
    from collections.abc import Callable


class FieldValidationError(Exception):
    """Raised when field value validation fails.

    Attributes:
        field_name: Name of the field that failed validation
        message: Human-readable error message
        value: The value that failed validation
    """

    def __init__(self, field_name: str, message: str, value: Any = None):
        self.field_name = field_name
        self.message = message
        self.value = value
        super().__init__(f"{field_name}: {message}")


def validate_field_value(
    field_name: str,
    value: Any,
    field_type: FieldType,
    required: bool = False,
    choices: list[str] | None = None,
    validation_rules: dict[str, Any] | None = None,
) -> Any:
    """Validate and coerce a field value.

    Main entry point for field validation. Dispatches to type-specific
    validators and applies common validation rules.

    Args:
        field_name: Name of the field (for error messages)
        value: Value to validate
        field_type: Expected field type
        required: Whether field is required
        choices: Valid choices for SELECT/MULTISELECT fields
        validation_rules: Additional validation rules dict with keys like:
            - min: Minimum numeric value
            - max: Maximum numeric value
            - min_length: Minimum string length
            - max_length: Maximum string length
            - pattern: Regex pattern for strings

    Returns:
        Validated (and possibly coerced) value

    Raises:
        FieldValidationError: If validation fails

    Example:
        >>> validate_field_value("age", "25", FieldType.NUMBER, validation_rules={"min": 0})
        25
    """
    # Handle None/empty
    if value is None or value == "":
        if required:
            raise FieldValidationError(field_name, "Field is required")
        return None

    # Use module-level constant instead of recreating dict
    validator: Callable[[str, Any, list[str] | None, dict[str, Any] | None], Any] = (
        _TYPE_VALIDATORS.get(field_type, _validate_text)
    )
    return validator(field_name, value, choices, validation_rules)


def _validate_text(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> str:
    """Validate text field.

    Converts value to string and validates length constraints.
    """
    text = str(value)

    if rules:
        if "min_length" in rules and len(text) < rules["min_length"]:
            raise FieldValidationError(
                field_name, f"Must be at least {rules['min_length']} characters"
            )
        if "max_length" in rules and len(text) > rules["max_length"]:
            raise FieldValidationError(
                field_name, f"Must be at most {rules['max_length']} characters"
            )
        if "pattern" in rules and not re.match(rules["pattern"], text):
            raise FieldValidationError(field_name, "Does not match required pattern")

    return text


def _validate_number(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> int | float:
    """Validate number field.

    Converts value to int or float based on presence of decimal point.
    """
    try:
        if isinstance(value, bool):
            raise ValueError("Boolean not allowed")
        # Determine if float or int based on string representation
        str_value = str(value)
        if "." in str_value:
            num: int | float = float(value)
        else:
            num = int(value)
    except (ValueError, TypeError) as e:
        raise FieldValidationError(field_name, "Must be a number", value) from e

    if rules:
        if "min" in rules and num < rules["min"]:
            raise FieldValidationError(field_name, f"Must be at least {rules['min']}")
        if "max" in rules and num > rules["max"]:
            raise FieldValidationError(field_name, f"Must be at most {rules['max']}")

    return num


def _validate_boolean(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> bool:
    """Validate boolean field.

    Accepts bool, or string representations like "true", "false", "1", "0".
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        if value.lower() in ("true", "1", "yes"):
            return True
        if value.lower() in ("false", "0", "no"):
            return False
    raise FieldValidationError(field_name, "Must be a boolean", value)


def _validate_date(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> str:
    """Validate date field.

    Accepts date objects or ISO format strings (YYYY-MM-DD).
    Returns ISO format string.
    """
    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, str):
        try:
            # Validate by parsing
            date.fromisoformat(value)
            return value
        except ValueError:
            pass
    raise FieldValidationError(field_name, "Must be a valid date (YYYY-MM-DD)", value)


def _validate_datetime(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> str:
    """Validate datetime field.

    Accepts datetime objects or ISO format strings.
    Returns ISO format string.
    """
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, str):
        try:
            # Handle Z suffix for UTC
            normalized = value.replace("Z", "+00:00")
            datetime.fromisoformat(normalized)
            return value
        except ValueError:
            pass
    raise FieldValidationError(field_name, "Must be a valid datetime", value)


def _validate_email(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> str:
    """Validate email field.

    Basic email format validation. Returns lowercase email.
    """
    email = str(value).strip().lower()
    # Basic email pattern - not overly strict
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, email):
        raise FieldValidationError(field_name, "Must be a valid email address", value)
    return email


def _validate_url(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> str:
    """Validate URL field.

    Validates URL has scheme and netloc.
    """
    url = str(value).strip()
    try:
        result = urlparse(url)
        if not all([result.scheme, result.netloc]):
            raise ValueError("Missing scheme or netloc")
    except Exception as e:
        raise FieldValidationError(field_name, "Must be a valid URL", value) from e
    return url


def _validate_currency(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> str:
    """Validate currency field.

    Converts to Decimal with 2 decimal places, returns as string.
    """
    try:
        dec = Decimal(str(value))
        # Round to 2 decimal places
        dec = dec.quantize(Decimal("0.01"))
        return str(dec)
    except (InvalidOperation, ValueError) as e:
        raise FieldValidationError(
            field_name, "Must be a valid currency amount", value
        ) from e


def _validate_percentage(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> float:
    """Validate percentage field.

    Must be a number between 0 and 100.
    """
    try:
        pct = float(value)
    except (ValueError, TypeError) as e:
        raise FieldValidationError(field_name, "Must be a number", value) from e

    if pct < 0 or pct > 100:
        raise FieldValidationError(field_name, "Must be between 0 and 100", value)

    return pct


def _validate_select(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> str:
    """Validate single-select field.

    Must be one of the provided choices.
    """
    val = str(value)
    if choices and val not in choices:
        choices_str = ", ".join(choices)
        raise FieldValidationError(field_name, f"Must be one of: {choices_str}", value)
    return val


def _validate_multiselect(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> list[str]:
    """Validate multi-select field.

    Accepts comma-separated string or list. All values must be in choices.
    """
    if isinstance(value, str):
        values = [v.strip() for v in value.split(",") if v.strip()]
    elif isinstance(value, list):
        values = [str(v) for v in value]
    else:
        raise FieldValidationError(field_name, "Must be a list", value)

    if choices:
        invalid = [v for v in values if v not in choices]
        if invalid:
            invalid_str = ", ".join(invalid)
            raise FieldValidationError(
                field_name, f"Invalid choices: {invalid_str}", value
            )

    return values


def _validate_reference(
    field_name: str,
    value: Any,
    choices: list[str] | None,
    rules: dict[str, Any] | None,
) -> str:
    """Validate reference field (UUID).

    Must be a valid UUID string.
    """
    try:
        # Validate by parsing
        UUID(str(value))
        return str(value)
    except ValueError as e:
        raise FieldValidationError(field_name, "Must be a valid UUID", value) from e


# Module-level constant - created once at import time for performance
# Avoids recreating the dispatch dictionary on every validate_field_value() call
_TYPE_VALIDATORS: dict[
    FieldType,
    Callable[[str, Any, list[str] | None, dict[str, Any] | None], Any],
] = {
    FieldType.TEXT: _validate_text,
    FieldType.TEXTAREA: _validate_text,
    FieldType.NUMBER: _validate_number,
    FieldType.BOOLEAN: _validate_boolean,
    FieldType.DATE: _validate_date,
    FieldType.DATETIME: _validate_datetime,
    FieldType.EMAIL: _validate_email,
    FieldType.URL: _validate_url,
    FieldType.PHONE: _validate_text,  # Basic validation for now
    FieldType.CURRENCY: _validate_currency,
    FieldType.PERCENTAGE: _validate_percentage,
    FieldType.SELECT: _validate_select,
    FieldType.MULTISELECT: _validate_multiselect,
    FieldType.REFERENCE: _validate_reference,
}
