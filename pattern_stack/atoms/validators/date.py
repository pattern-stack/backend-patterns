"""Date and time validation utilities.

This module provides comprehensive date and time validation functions with timezone
support, format validation, and range checking. All validators are pure functions
with clear error messages and internationalization support.
"""

import re
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo, available_timezones

from pattern_stack.atoms.validators.string import ValidationError, _format_error

# Date/time error message templates
DATE_ERROR_MESSAGES = {
    "not_date": "Value must be a date",
    "not_datetime": "Value must be a datetime",
    "not_time": "Value must be a time",
    "invalid_date_format": "Invalid date format. Expected: {expected_format}",
    "invalid_datetime_format": "Invalid datetime format. Expected: {expected_format}",
    "invalid_time_format": "Invalid time format. Expected: {expected_format}",
    "date_too_early": "Date cannot be earlier than {min_date}",
    "date_too_late": "Date cannot be later than {max_date}",
    "datetime_too_early": "Datetime cannot be earlier than {min_datetime}",
    "datetime_too_late": "Datetime cannot be later than {max_datetime}",
    "time_too_early": "Time cannot be earlier than {min_time}",
    "time_too_late": "Time cannot be later than {max_time}",
    "not_in_future": "Date/time must be in the future",
    "not_in_past": "Date/time must be in the past",
    "not_today": "Date must be today",
    "invalid_timezone": "Invalid timezone: {timezone}",
    "timezone_required": "Timezone information is required",
    "timezone_not_allowed": "Timezone information is not allowed",
    "invalid_weekday": "Date must be on a {weekday}",
    "invalid_age": "Age must be between {min_age} and {max_age} years",
    "leap_year_required": "Date must be in a leap year",
    "not_leap_year": "Date must not be in a leap year",
    "invalid_duration": "Invalid duration format",
    "duration_too_long": "Duration cannot exceed {max_duration}",
    "duration_too_short": "Duration must be at least {min_duration}",
}

DateTimeType = date | datetime | time


def is_date(value: Any) -> bool:
    """Check if value is a date."""
    return isinstance(value, date) and not isinstance(value, datetime)


def is_datetime(value: Any) -> bool:
    """Check if value is a datetime."""
    return isinstance(value, datetime)


def is_time(value: Any) -> bool:
    """Check if value is a time."""
    return isinstance(value, time)


def validate_date_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is a date."""
    if not is_date(value):
        messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_date", custom_messages=messages))


def validate_datetime_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is a datetime."""
    if not is_datetime(value):
        messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_datetime", custom_messages=messages))


def validate_time_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is a time."""
    if not is_time(value):
        messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_time", custom_messages=messages))


def parse_date_string(
    value: str,
    format_string: str = "%Y-%m-%d",
    custom_messages: dict[str, str] | None = None,
) -> date:
    """Parse date string with validation."""
    if not isinstance(value, str):
        raise ValueError("Value must be a string")

    try:
        parsed_datetime = datetime.strptime(value, format_string)  # noqa: DTZ007
        return parsed_datetime.date()
    except ValueError as err:
        messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "invalid_date_format",
                {"expected_format": format_string},
                custom_messages=messages,
            )
        ) from err


def parse_datetime_string(
    value: str,
    format_string: str = "%Y-%m-%d %H:%M:%S",
    custom_messages: dict[str, str] | None = None,
) -> datetime:
    """Parse datetime string with validation."""
    if not isinstance(value, str):
        raise ValueError("Value must be a string")

    try:
        return datetime.strptime(value, format_string)  # noqa: DTZ007
    except ValueError as err:
        messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "invalid_datetime_format",
                {"expected_format": format_string},
                custom_messages=messages,
            )
        ) from err


def parse_time_string(
    value: str,
    format_string: str = "%H:%M:%S",
    custom_messages: dict[str, str] | None = None,
) -> time:
    """Parse time string with validation."""
    if not isinstance(value, str):
        raise ValueError("Value must be a string")

    try:
        parsed_datetime = datetime.strptime(value, format_string)  # noqa: DTZ007
        return parsed_datetime.time()
    except ValueError as err:
        messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "invalid_time_format",
                {"expected_format": format_string},
                custom_messages=messages,
            )
        ) from err


def validate_date_range(
    value: date,
    min_date: date | None = None,
    max_date: date | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that date is within specified range."""
    validate_date_type(value, custom_messages)

    messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}

    if min_date and value < min_date:
        raise ValidationError(
            _format_error(
                "date_too_early", {"min_date": min_date}, custom_messages=messages
            )
        )

    if max_date and value > max_date:
        raise ValidationError(
            _format_error(
                "date_too_late", {"max_date": max_date}, custom_messages=messages
            )
        )


def validate_datetime_range(
    value: datetime,
    min_datetime: datetime | None = None,
    max_datetime: datetime | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that datetime is within specified range."""
    validate_datetime_type(value, custom_messages)

    messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}

    if min_datetime and value < min_datetime:
        raise ValidationError(
            _format_error(
                "datetime_too_early",
                {"min_datetime": min_datetime},
                custom_messages=messages,
            )
        )

    if max_datetime and value > max_datetime:
        raise ValidationError(
            _format_error(
                "datetime_too_late",
                {"max_datetime": max_datetime},
                custom_messages=messages,
            )
        )


def validate_time_range(
    value: time,
    min_time: time | None = None,
    max_time: time | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that time is within specified range."""
    validate_time_type(value, custom_messages)

    messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}

    if min_time and value < min_time:
        raise ValidationError(
            _format_error(
                "time_too_early", {"min_time": min_time}, custom_messages=messages
            )
        )

    if max_time and value > max_time:
        raise ValidationError(
            _format_error(
                "time_too_late", {"max_time": max_time}, custom_messages=messages
            )
        )


def validate_future_date(
    value: date | datetime, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that date/datetime is in the future."""
    if isinstance(value, datetime):
        validate_datetime_type(value, custom_messages)
        now_dt = datetime.now(value.tzinfo)
        if value <= now_dt:
            messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
            raise ValidationError(
                _format_error("not_in_future", custom_messages=messages)
            )
    else:
        validate_date_type(value, custom_messages)
        now_date = datetime.now(UTC).date()
        if value <= now_date:
            messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
            raise ValidationError(
                _format_error("not_in_future", custom_messages=messages)
            )


def validate_past_date(
    value: date | datetime, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that date/datetime is in the past."""
    if isinstance(value, datetime):
        validate_datetime_type(value, custom_messages)
        now_dt = datetime.now(value.tzinfo)
        if value >= now_dt:
            messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
            raise ValidationError(
                _format_error("not_in_past", custom_messages=messages)
            )
    else:
        validate_date_type(value, custom_messages)
        now_date = datetime.now(UTC).date()
        if value >= now_date:
            messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
            raise ValidationError(
                _format_error("not_in_past", custom_messages=messages)
            )


def validate_today(
    value: date | datetime, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that date is today."""
    if isinstance(value, datetime):
        validate_datetime_type(value, custom_messages)
        today = datetime.now(value.tzinfo).date()
        check_date = value.date()
    else:
        validate_date_type(value, custom_messages)
        today = datetime.now(UTC).date()
        check_date = value

    if check_date != today:
        messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_today", custom_messages=messages))


def validate_timezone(
    value: datetime,
    required_timezone: str | None = None,
    require_timezone: bool = False,
    allow_timezone: bool = True,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate timezone information on datetime."""
    validate_datetime_type(value, custom_messages)

    messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
    has_timezone = value.tzinfo is not None

    if require_timezone and not has_timezone:
        raise ValidationError(
            _format_error("timezone_required", custom_messages=messages)
        )

    if not allow_timezone and has_timezone:
        raise ValidationError(
            _format_error("timezone_not_allowed", custom_messages=messages)
        )

    if required_timezone and has_timezone:
        if isinstance(value.tzinfo, ZoneInfo):
            timezone_name = str(value.tzinfo)
        elif value.tzinfo == UTC:
            timezone_name = "UTC"
        else:
            timezone_name = str(value.tzinfo)

        if timezone_name != required_timezone:
            raise ValidationError(
                _format_error(
                    "invalid_timezone",
                    {"timezone": timezone_name},
                    custom_messages=messages,
                )
            )


def validate_weekday(
    value: date | datetime,
    allowed_weekdays: list[int],
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that date falls on allowed weekdays.

    Args:
        value: Date or datetime to validate
        allowed_weekdays: List of allowed weekdays (0=Monday, 6=Sunday)
        custom_messages: Custom error messages
    """
    if isinstance(value, datetime):
        validate_datetime_type(value, custom_messages)
        check_date = value.date()
    else:
        validate_date_type(value, custom_messages)
        check_date = value

    weekday = check_date.weekday()

    if weekday not in allowed_weekdays:
        messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
        weekday_names = [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ]
        allowed_names = [weekday_names[day] for day in allowed_weekdays]
        raise ValidationError(
            _format_error(
                "invalid_weekday",
                {"weekday": ", ".join(allowed_names)},
                custom_messages=messages,
            )
        )


def validate_age(
    birth_date: date,
    min_age: int | None = None,
    max_age: int | None = None,
    reference_date: date | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate age based on birth date."""
    validate_date_type(birth_date, custom_messages)

    if reference_date is None:
        reference_date = datetime.now(UTC).date()

    # Calculate age
    age = reference_date.year - birth_date.year
    if reference_date < birth_date.replace(year=reference_date.year):
        age -= 1

    messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}

    if min_age is not None and age < min_age:
        raise ValidationError(
            _format_error(
                "invalid_age",
                {"min_age": min_age, "max_age": max_age or "∞"},
                custom_messages=messages,
            )
        )

    if max_age is not None and age > max_age:
        raise ValidationError(
            _format_error(
                "invalid_age",
                {"min_age": min_age or 0, "max_age": max_age},
                custom_messages=messages,
            )
        )


def validate_leap_year(
    value: date | datetime | int,
    must_be_leap: bool = True,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate leap year requirement."""
    if isinstance(value, (date, datetime)):
        year = value.year
    elif isinstance(value, int):
        year = value
    else:
        raise ValueError("Value must be a date, datetime, or year integer")

    is_leap = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)

    messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}

    if must_be_leap and not is_leap:
        raise ValidationError(
            _format_error("leap_year_required", custom_messages=messages)
        )
    if not must_be_leap and is_leap:
        raise ValidationError(_format_error("not_leap_year", custom_messages=messages))


def parse_duration_string(
    value: str, custom_messages: dict[str, str] | None = None
) -> timedelta:
    """Parse duration string (e.g., '1d 2h 30m 45s') into timedelta."""
    if not isinstance(value, str):
        raise ValueError("Value must be a string")

    messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}

    # Pattern to match duration components
    pattern = re.compile(
        r"(?:(?P<days>\d+)d)?"
        r"(?:(?P<hours>\d+)h)?"
        r"(?:(?P<minutes>\d+)m)?"
        r"(?:(?P<seconds>\d+)s)?"
    )

    match = pattern.match(value.strip())
    if not match:
        raise ValidationError(
            _format_error("invalid_duration", custom_messages=messages)
        )

    parts = match.groupdict()
    time_params = {}

    for name, value in parts.items():
        if value:
            time_params[name] = int(value)

    if not time_params:
        raise ValidationError(
            _format_error("invalid_duration", custom_messages=messages)
        )

    return timedelta(**time_params)


def validate_duration_range(
    value: timedelta,
    min_duration: timedelta | None = None,
    max_duration: timedelta | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that duration is within specified range."""
    if not isinstance(value, timedelta):
        raise ValueError("Value must be a timedelta")

    messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}

    if min_duration and value < min_duration:
        raise ValidationError(
            _format_error(
                "duration_too_short",
                {"min_duration": min_duration},
                custom_messages=messages,
            )
        )

    if max_duration and value > max_duration:
        raise ValidationError(
            _format_error(
                "duration_too_long",
                {"max_duration": max_duration},
                custom_messages=messages,
            )
        )


def validate_timezone_name(
    timezone_name: str, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that timezone name is valid."""
    if not isinstance(timezone_name, str):
        raise ValueError("Timezone name must be a string")

    valid_timezones = available_timezones()

    if timezone_name not in valid_timezones and timezone_name != "UTC":
        messages = {**DATE_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "invalid_timezone",
                {"timezone": timezone_name},
                custom_messages=messages,
            )
        )


# Async versions for consistency
async def validate_date_type_async(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Async version of validate_date_type."""
    validate_date_type(value, custom_messages)


async def validate_datetime_type_async(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Async version of validate_datetime_type."""
    validate_datetime_type(value, custom_messages)


async def validate_future_date_async(
    value: date | datetime, custom_messages: dict[str, str] | None = None
) -> None:
    """Async version of validate_future_date."""
    validate_future_date(value, custom_messages)


async def validate_past_date_async(
    value: date | datetime, custom_messages: dict[str, str] | None = None
) -> None:
    """Async version of validate_past_date."""
    validate_past_date(value, custom_messages)


async def validate_age_async(
    birth_date: date,
    min_age: int | None = None,
    max_age: int | None = None,
    reference_date: date | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_age."""
    validate_age(birth_date, min_age, max_age, reference_date, custom_messages)


async def validate_timezone_async(
    value: datetime,
    required_timezone: str | None = None,
    require_timezone: bool = False,
    allow_timezone: bool = True,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_timezone."""
    validate_timezone(
        value, required_timezone, require_timezone, allow_timezone, custom_messages
    )
