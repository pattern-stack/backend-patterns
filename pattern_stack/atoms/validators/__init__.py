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
    # Core
    "ValidationError",
    "__version__",
    # String validators
    "is_string",
    "validate_string_type",
    "validate_required",
    "validate_length",
    "validate_pattern",
    "validate_email",
    "validate_url",
    "validate_phone",
    "validate_uuid",
    "validate_credit_card",
    "validate_contains_none",
    "validate_alpha_only",
    "validate_alphanumeric_only",
    "validate_numeric_only",
    "validate_case",
    "validate_no_leading_trailing_whitespace",
    "sanitize_unicode",
    "validate_required_async",
    "validate_email_async",
    "validate_url_async",
    "validate_phone_async",
    "validate_uuid_async",
    "validate_credit_card_async",
    # Numeric validators
    "is_numeric",
    "is_integer",
    "is_float",
    "is_decimal",
    "validate_numeric_type",
    "validate_integer_type",
    "validate_float_type",
    "validate_positive",
    "validate_negative",
    "validate_non_negative",
    "validate_non_positive",
    "validate_zero",
    "validate_non_zero",
    "validate_min_value",
    "validate_max_value",
    "validate_range",
    "validate_multiple_of",
    "validate_decimal_places",
    "validate_finite",
    "validate_safe_division",
    "validate_integer_conversion",
    "validate_no_overflow",
    "validate_precision",
    "safe_decimal_conversion",
    "validate_numeric_type_async",
    "validate_range_async",
    "validate_positive_async",
    "validate_multiple_of_async",
    "validate_decimal_places_async",
    # Date/time validators
    "is_date",
    "is_datetime",
    "is_time",
    "validate_date_type",
    "validate_datetime_type",
    "validate_time_type",
    "parse_date_string",
    "parse_datetime_string",
    "parse_time_string",
    "validate_date_range",
    "validate_datetime_range",
    "validate_time_range",
    "validate_future_date",
    "validate_past_date",
    "validate_today",
    "validate_timezone",
    "validate_timezone_name",
    "validate_weekday",
    "validate_age",
    "validate_leap_year",
    "parse_duration_string",
    "validate_duration_range",
    "validate_date_type_async",
    "validate_datetime_type_async",
    "validate_future_date_async",
    "validate_past_date_async",
    "validate_age_async",
    "validate_timezone_async",
    # Collection validators
    "is_collection",
    "is_list",
    "is_tuple",
    "is_set",
    "is_dict",
    "validate_collection_type",
    "validate_list_type",
    "validate_tuple_type",
    "validate_set_type",
    "validate_dict_type",
    "validate_not_empty",
    "validate_collection_length",
    "validate_no_duplicates",
    "validate_all_items",
    "validate_all_items_type",
    "validate_choices",
    "validate_subset",
    "validate_superset",
    "validate_disjoint",
    "validate_has_intersection",
    "validate_dict_keys",
    "validate_dict_values",
    "validate_dict_key_types",
    "validate_dict_value_types",
    "validate_nested_collection",
    "validate_collection_type_async",
    "validate_collection_length_async",
    "validate_all_items_async",
    "validate_dict_keys_async",
    "validate_choices_async",
    # Composite validators
    "CompositeValidationError",
    "validate_all",
    "validate_any",
    "conditional_validator",
    "create_schema_validator",
    "dependent_fields_validator",
    "mutually_exclusive_validator",
    "at_least_one_validator",
    "create_validation_pipeline",
    "create_custom_combination_validator",
    "chain_validators",
    "optional_validator",
    "create_type_switch_validator",
    "create_value_switch_validator",
    "validator",
    "validate_all_async",
    "validate_any_async",
    "create_async_schema_validator",
]
