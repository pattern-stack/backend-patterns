"""Pattern Stack Validation Atoms.

This module provides comprehensive validation utilities for the Pattern Stack framework.
All validators are pure functions with clear, actionable error messages and i18n support.

The validation system is organized into several modules:
- string: String validation (email, URL, phone, UUID, credit card, etc.)
- numeric: Numeric validation (ranges, types, precision, etc.)
- date: Date/time validation (ranges, formats, timezones, etc.)
- collection: Collection validation (lists, dicts, sets, etc.)
- composite: Complex validation logic and validator composition

Example usage:
    from pattern_stack.atoms.validators import validate_email, validate_range

    # String validation
    validate_email("user@example.com")

    # Numeric validation
    validate_range(5, min_value=1, max_value=10)

    # Composite validation
    from pattern_stack.atoms.validators import validate_all, validate_required

    validate_all("test@example.com", [validate_required, validate_email])
"""

# Core validation infrastructure
# Collection validators
from pattern_stack.atoms.validators.collection import (
    # Type checks
    is_collection,
    is_dict,
    is_list,
    is_set,
    is_tuple,
    # Item validation
    validate_all_items,
    validate_all_items_async,
    validate_all_items_type,
    validate_choices,
    validate_choices_async,
    validate_collection_type,
    # Async versions
    validate_collection_type_async,
    validate_dict_key_types,
    # Dictionary validation
    validate_dict_keys,
    validate_dict_keys_async,
    validate_dict_type,
    validate_dict_value_types,
    validate_dict_values,
    validate_disjoint,
    validate_has_intersection,
    validate_list_type,
    # Advanced validation
    validate_nested_collection,
    validate_no_duplicates,
    # Basic validation
    validate_not_empty,
    validate_set_type,
    # Set operations
    validate_subset,
    validate_superset,
    validate_tuple_type,
)
from pattern_stack.atoms.validators.collection import (
    validate_length as validate_collection_length,
)
from pattern_stack.atoms.validators.collection import (
    validate_length_async as validate_collection_length_async,
)

# Composite validators
from pattern_stack.atoms.validators.composite import (
    # Composite validation classes
    CompositeValidationError,
    at_least_one_validator,
    # Utility functions
    chain_validators,
    # Conditional validation
    conditional_validator,
    create_async_schema_validator,
    # Custom validators
    create_custom_combination_validator,
    # Schema validation
    create_schema_validator,
    create_type_switch_validator,
    # Pipeline validation
    create_validation_pipeline,
    create_value_switch_validator,
    # Field relationships
    dependent_fields_validator,
    mutually_exclusive_validator,
    optional_validator,
    # Logical combination
    validate_all,
    # Async versions
    validate_all_async,
    validate_any,
    validate_any_async,
    # Decorator
    validator,
)

# Date/time validators
from pattern_stack.atoms.validators.date import (
    # Type checks
    is_date,
    is_datetime,
    is_time,
    # Parsing functions
    parse_date_string,
    parse_datetime_string,
    # Duration validation
    parse_duration_string,
    parse_time_string,
    validate_age,
    validate_age_async,
    # Range validation
    validate_date_range,
    validate_date_type,
    # Async versions
    validate_date_type_async,
    validate_datetime_range,
    validate_datetime_type,
    validate_datetime_type_async,
    validate_duration_range,
    # Temporal validation
    validate_future_date,
    validate_future_date_async,
    validate_leap_year,
    validate_past_date,
    validate_past_date_async,
    validate_time_range,
    validate_time_type,
    # Timezone validation
    validate_timezone,
    validate_timezone_async,
    validate_timezone_name,
    validate_today,
    # Specialized validation
    validate_weekday,
)

# Numeric validators
from pattern_stack.atoms.validators.numeric import (
    is_decimal,
    is_float,
    is_integer,
    # Type checks
    is_numeric,
    # Utility functions
    safe_decimal_conversion,
    validate_decimal_places,
    validate_decimal_places_async,
    validate_finite,
    validate_float_type,
    validate_integer_conversion,
    validate_integer_type,
    validate_max_value,
    # Range validation
    validate_min_value,
    # Mathematical validation
    validate_multiple_of,
    validate_multiple_of_async,
    validate_negative,
    validate_no_overflow,
    validate_non_negative,
    validate_non_positive,
    validate_non_zero,
    validate_numeric_type,
    # Async versions
    validate_numeric_type_async,
    # Sign validation
    validate_positive,
    validate_positive_async,
    validate_precision,
    validate_range,
    validate_range_async,
    validate_safe_division,
    validate_zero,
)

# String validators
from pattern_stack.atoms.validators.string import (
    ValidationError,
    # Type checks
    is_string,
    # Utility functions
    sanitize_unicode,
    validate_alpha_only,
    validate_alphanumeric_only,
    validate_case,
    # Content validation
    validate_contains_none,
    validate_credit_card,
    validate_credit_card_async,
    # Format validators
    validate_email,
    validate_email_async,
    # Length validation
    validate_length,
    validate_no_leading_trailing_whitespace,
    validate_numeric_only,
    # Pattern validation
    validate_pattern,
    validate_phone,
    validate_phone_async,
    validate_required,
    # Async versions
    validate_required_async,
    validate_string_type,
    validate_url,
    validate_url_async,
    validate_uuid,
    validate_uuid_async,
)

# Version info
__version__ = "0.1.0"

# Export all public symbols
__all__ = [
    "CompositeValidationError",
    "ValidationError",
    "__version__",
    "at_least_one_validator",
    "chain_validators",
    "conditional_validator",
    "create_async_schema_validator",
    "create_custom_combination_validator",
    "create_schema_validator",
    "create_type_switch_validator",
    "create_validation_pipeline",
    "create_value_switch_validator",
    "dependent_fields_validator",
    "is_collection",
    "is_date",
    "is_datetime",
    "is_decimal",
    "is_dict",
    "is_float",
    "is_integer",
    "is_list",
    "is_numeric",
    "is_set",
    "is_string",
    "is_time",
    "is_tuple",
    "mutually_exclusive_validator",
    "optional_validator",
    "parse_date_string",
    "parse_datetime_string",
    "parse_duration_string",
    "parse_time_string",
    "safe_decimal_conversion",
    "sanitize_unicode",
    "validate_age",
    "validate_age_async",
    "validate_all",
    "validate_all_async",
    "validate_all_items",
    "validate_all_items_async",
    "validate_all_items_type",
    "validate_alpha_only",
    "validate_alphanumeric_only",
    "validate_any",
    "validate_any_async",
    "validate_case",
    "validate_choices",
    "validate_choices_async",
    "validate_collection_length",
    "validate_collection_length_async",
    "validate_collection_type",
    "validate_collection_type_async",
    "validate_contains_none",
    "validate_credit_card",
    "validate_credit_card_async",
    "validate_date_range",
    "validate_date_type",
    "validate_date_type_async",
    "validate_datetime_range",
    "validate_datetime_type",
    "validate_datetime_type_async",
    "validate_decimal_places",
    "validate_decimal_places_async",
    "validate_dict_key_types",
    "validate_dict_keys",
    "validate_dict_keys_async",
    "validate_dict_type",
    "validate_dict_value_types",
    "validate_dict_values",
    "validate_disjoint",
    "validate_duration_range",
    "validate_email",
    "validate_email_async",
    "validate_finite",
    "validate_float_type",
    "validate_future_date",
    "validate_future_date_async",
    "validate_has_intersection",
    "validate_integer_conversion",
    "validate_integer_type",
    "validate_leap_year",
    "validate_length",
    "validate_list_type",
    "validate_max_value",
    "validate_min_value",
    "validate_multiple_of",
    "validate_multiple_of_async",
    "validate_negative",
    "validate_nested_collection",
    "validate_no_duplicates",
    "validate_no_leading_trailing_whitespace",
    "validate_no_overflow",
    "validate_non_negative",
    "validate_non_positive",
    "validate_non_zero",
    "validate_not_empty",
    "validate_numeric_only",
    "validate_numeric_type",
    "validate_numeric_type_async",
    "validate_past_date",
    "validate_past_date_async",
    "validate_pattern",
    "validate_phone",
    "validate_phone_async",
    "validate_positive",
    "validate_positive_async",
    "validate_precision",
    "validate_range",
    "validate_range_async",
    "validate_required",
    "validate_required_async",
    "validate_safe_division",
    "validate_set_type",
    "validate_string_type",
    "validate_subset",
    "validate_superset",
    "validate_time_range",
    "validate_time_type",
    "validate_timezone",
    "validate_timezone_async",
    "validate_timezone_name",
    "validate_today",
    "validate_tuple_type",
    "validate_url",
    "validate_url_async",
    "validate_uuid",
    "validate_uuid_async",
    "validate_weekday",
    "validate_zero",
    "validator",
]
