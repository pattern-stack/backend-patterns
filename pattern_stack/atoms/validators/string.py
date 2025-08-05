"""String validation utilities.

This module provides comprehensive string validation functions following pure functional
programming principles. All validators are stateless and return clear, actionable error
messages with internationalization support.
"""

import re
import unicodedata
from typing import TYPE_CHECKING, Any, Literal, cast

if TYPE_CHECKING:
    from collections.abc import Callable

# Error message templates (supports i18n replacement)
ERROR_MESSAGES = {
    "required": "This field is required",
    "string_type": "Value must be a string",
    "min_length": "String must be at least {min_length} characters long",
    "max_length": "String must be no more than {max_length} characters long",
    "exact_length": "String must be exactly {length} characters long",
    "pattern_mismatch": "String does not match required pattern",
    "invalid_email": "Invalid email address format",
    "invalid_url": "Invalid URL format",
    "invalid_phone": "Invalid phone number format",
    "invalid_uuid": "Invalid UUID format",
    "contains_forbidden": "String contains forbidden characters or words",
    "not_alpha": "String must contain only alphabetic characters",
    "not_alphanumeric": "String must contain only alphanumeric characters",
    "not_numeric": "String must contain only numeric characters",
    "case_mismatch": "String must be {case}",
    "whitespace_invalid": "String contains invalid whitespace",
    "invalid_credit_card": "Invalid credit card number",
    "invalid_length": "Invalid length",
}


class ValidationError(Exception):
    """Validation error with detailed information."""

    def __init__(
        self,
        message: str,
        field: str | None = None,
        code: str | None = None,
        context: dict[str, Any] | None = None,
    ):
        self.message = message
        self.field = field
        self.code = code
        self.context = context or {}
        super().__init__(message)


def _format_error(
    key: str,
    context: dict[str, Any] | None = None,
    custom_messages: dict[str, str] | None = None,
) -> str:
    """Format error message with context and i18n support."""
    messages = custom_messages or ERROR_MESSAGES
    template = messages.get(key, key)
    if context:
        return template.format(**context)
    return template


def is_string(value: Any) -> bool:
    """Check if value is a string."""
    return isinstance(value, str)


def validate_required(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that a value is not None, empty, or whitespace-only."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError(
            _format_error("required", custom_messages=custom_messages)
        )


def validate_string_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is a string."""
    if not is_string(value):
        raise ValidationError(
            _format_error("string_type", custom_messages=custom_messages)
        )


def validate_length(
    value: str,
    min_length: int | None = None,
    max_length: int | None = None,
    exact_length: int | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate string length constraints."""
    validate_string_type(value, custom_messages)

    length = len(value)

    if exact_length is not None:
        if length != exact_length:
            raise ValidationError(
                _format_error("exact_length", {"length": exact_length}, custom_messages)
            )
    else:
        if min_length is not None and length < min_length:
            raise ValidationError(
                _format_error("min_length", {"min_length": min_length}, custom_messages)
            )

        if max_length is not None and length > max_length:
            raise ValidationError(
                _format_error("max_length", {"max_length": max_length}, custom_messages)
            )


def validate_pattern(
    value: str,
    pattern: str | re.Pattern[str],
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate string against a regex pattern."""
    validate_string_type(value, custom_messages)

    if isinstance(pattern, str):
        pattern = re.compile(pattern)

    if not pattern.match(value):
        raise ValidationError(
            _format_error("pattern_mismatch", custom_messages=custom_messages)
        )


def validate_email(value: str, custom_messages: dict[str, str] | None = None) -> None:
    """Validate email address format using RFC-compliant regex."""
    validate_string_type(value, custom_messages)

    # Check for consecutive dots which are not allowed
    if ".." in value:
        raise ValidationError(
            _format_error("invalid_email", custom_messages=custom_messages)
        )

    # RFC 5322 compliant email regex (simplified but robust)
    # Require at least one dot in domain part
    email_pattern = re.compile(
        r"^[a-zA-Z0-9.!#$%&\'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
        r"(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$"
    )

    if not email_pattern.match(value):
        raise ValidationError(
            _format_error("invalid_email", custom_messages=custom_messages)
        )


def validate_url(
    value: str,
    schemes: list[str] | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate URL format."""
    validate_string_type(value, custom_messages)

    schemes = schemes or ["http", "https"]
    scheme_pattern = "|".join(schemes)

    # Basic URL validation pattern - supports domains, localhost, and IP addresses
    url_pattern = re.compile(
        rf"^({scheme_pattern})://"
        r"(?:"
        r"(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"  # Domain with TLD
        r"localhost|"  # Localhost
        r"(?:[0-9]{1,3}\.){3}[0-9]{1,3}"  # IPv4 address
        r")"
        r"(?::[0-9]+)?"
        r"(?:/?|[/?]\S+)$",
        re.IGNORECASE,
    )

    if not url_pattern.match(value):
        raise ValidationError(
            _format_error("invalid_url", custom_messages=custom_messages)
        )


def validate_phone(
    value: str,
    country_code: str | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate phone number format.

    Supports international format with optional country code validation.
    """
    validate_string_type(value, custom_messages)

    # Remove common separators for validation
    cleaned = re.sub(r"[\s\-\(\)\.]", "", value)

    if country_code == "US":
        # US phone number: 10 digits, optional +1 prefix
        # Format: (country code 1)? + area code (2-9XX) + exchange (XXX) + number (XXXX)
        pattern = re.compile(r"^(\+?1)?[2-9]\d{2}\d{3}\d{4}$")
    else:
        # International format: + followed by 7-15 digits
        pattern = re.compile(r"^\+[1-9]\d{6,14}$")

    if not pattern.match(cleaned):
        raise ValidationError(
            _format_error("invalid_phone", custom_messages=custom_messages)
        )


def validate_uuid(
    value: str,
    version: int | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate UUID format."""
    validate_string_type(value, custom_messages)

    # Standard UUID pattern
    uuid_pattern = re.compile(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE
    )

    if not uuid_pattern.match(value):
        raise ValidationError(
            _format_error("invalid_uuid", custom_messages=custom_messages)
        )

    # Version-specific validation
    if version is not None:
        version_digit = value[14]  # 15th character (0-indexed)
        if version_digit != str(version):
            raise ValidationError(
                _format_error("invalid_uuid", custom_messages=custom_messages)
            )


def validate_contains_none(
    value: str,
    forbidden: list[str],
    case_sensitive: bool = True,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that string doesn't contain forbidden substrings."""
    validate_string_type(value, custom_messages)

    check_value = value if case_sensitive else value.lower()

    for forbidden_item in forbidden:
        check_forbidden = forbidden_item if case_sensitive else forbidden_item.lower()
        if check_forbidden in check_value:
            raise ValidationError(
                _format_error("contains_forbidden", custom_messages=custom_messages)
            )


def validate_alpha_only(
    value: str, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that string contains only alphabetic characters."""
    validate_string_type(value, custom_messages)

    if not value.isalpha():
        raise ValidationError(
            _format_error("not_alpha", custom_messages=custom_messages)
        )


def validate_alphanumeric_only(
    value: str, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that string contains only alphanumeric characters."""
    validate_string_type(value, custom_messages)

    if not value.isalnum():
        raise ValidationError(
            _format_error("not_alphanumeric", custom_messages=custom_messages)
        )


def validate_numeric_only(
    value: str, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that string contains only numeric characters."""
    validate_string_type(value, custom_messages)

    if not value.isdigit():
        raise ValidationError(
            _format_error("not_numeric", custom_messages=custom_messages)
        )


def validate_case(
    value: str, case: str, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate string case (upper, lower, title, capitalize)."""
    validate_string_type(value, custom_messages)

    case_validators: dict[str, Callable[[str], bool]] = {
        "upper": lambda s: s.isupper(),
        "lower": lambda s: s.islower(),
        "title": lambda s: s.istitle(),
        "capitalize": lambda s: s == s.capitalize(),
    }

    validator = case_validators.get(case.lower())
    if not validator:
        raise ValueError(f"Invalid case type: {case}")

    if not validator(value):
        raise ValidationError(
            _format_error("case_mismatch", {"case": case}, custom_messages)
        )


def validate_no_leading_trailing_whitespace(
    value: str, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that string has no leading or trailing whitespace."""
    validate_string_type(value, custom_messages)

    if value != value.strip():
        raise ValidationError(
            _format_error("whitespace_invalid", custom_messages=custom_messages)
        )


def sanitize_unicode(value: str, form: str = "NFC") -> str:
    """Normalize Unicode string to prevent security issues."""
    # Type is already constrained to str by type hint
    # Cast form to the correct literal type for mypy
    norm_form = cast("Literal['NFC', 'NFD', 'NFKC', 'NFKD']", form)
    return unicodedata.normalize(norm_form, value)


def validate_credit_card(
    value: str, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate credit card number using Luhn algorithm."""
    validate_string_type(value, custom_messages)

    # Remove spaces and dashes
    cleaned = re.sub(r"[\s\-]", "", value)

    # Must be all digits
    if not cleaned.isdigit():
        raise ValidationError(
            _format_error("not_numeric", custom_messages=custom_messages)
        )

    # Must be 13-19 digits (typical card lengths)
    if not 13 <= len(cleaned) <= 19:
        raise ValidationError(
            _format_error("invalid_length", custom_messages=custom_messages)
        )

    # Luhn algorithm validation
    def luhn_check(card_num: str) -> bool:
        """Implementation of Luhn algorithm for credit card validation."""
        digits = [int(d) for d in card_num]
        checksum = 0

        # Process digits from right to left
        for i, digit in enumerate(reversed(digits)):
            if i % 2 == 1:  # Every second digit from the right
                digit *= 2
                if digit > 9:
                    digit -= 9
            checksum += digit

        return checksum % 10 == 0

    if not luhn_check(cleaned):
        raise ValidationError(
            _format_error("invalid_credit_card", custom_messages=custom_messages)
        )


# Async versions of validators for consistency
async def validate_required_async(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Async version of validate_required."""
    validate_required(value, custom_messages)


async def validate_email_async(
    value: str, custom_messages: dict[str, str] | None = None
) -> None:
    """Async version of validate_email."""
    validate_email(value, custom_messages)


async def validate_url_async(
    value: str,
    schemes: list[str] | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_url."""
    validate_url(value, schemes, custom_messages)


async def validate_phone_async(
    value: str,
    country_code: str | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_phone."""
    validate_phone(value, country_code, custom_messages)


async def validate_uuid_async(
    value: str,
    version: int | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_uuid."""
    validate_uuid(value, version, custom_messages)


async def validate_credit_card_async(
    value: str, custom_messages: dict[str, str] | None = None
) -> None:
    """Async version of validate_credit_card."""
    validate_credit_card(value, custom_messages)
