"""Composite validation utilities.

This module provides tools for combining multiple validators, creating conditional
validation logic, and building complex validation rules. All validators are pure
functions with clear error messages and internationalization support.
"""

import functools
from collections.abc import Awaitable, Callable
from typing import Any, Protocol, cast

from pattern_stack.atoms.validators.string import ValidationError, _format_error

# Composite error message templates
COMPOSITE_ERROR_MESSAGES = {
    "all_validators_failed": "All validation conditions must be met",
    "any_validator_failed": "At least one validation condition must be met",
    "conditional_failed": "Conditional validation failed: {condition}",
    "schema_validation_failed": "Schema validation failed",
    "field_validation_failed": "Field '{field}' validation failed: {error}",
    "dependent_field_missing": "Field '{field}' is required when '{dependent_field}' is provided",
    "mutually_exclusive_fields": "Fields {fields} are mutually exclusive",
    "at_least_one_required": "At least one of the following fields is required: {fields}",
    "invalid_combination": "Invalid combination of values",
    "pipeline_failed": "Validation pipeline failed at step {step}: {error}",
}

ValidatorFunction = Callable[[Any], None]
ConditionalValidator = Callable[[Any], bool]


class ValidatorWithName(Protocol):
    """Protocol for validators with a name attribute."""

    def __call__(self, value: Any) -> None:
        """Call the validator."""
        ...

    validator_name: str


class CompositeValidationError(ValidationError):
    """Enhanced validation error for composite validators."""

    def __init__(
        self, message: str, errors: list[ValidationError] | None = None, **kwargs: Any
    ) -> None:
        super().__init__(message, **kwargs)
        self.errors = errors or []


def validate_all(
    value: Any,
    validators: list[ValidatorFunction],
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that value passes ALL provided validators."""
    messages = {**COMPOSITE_ERROR_MESSAGES, **(custom_messages or {})}
    errors = []

    for validator in validators:
        try:
            validator(value)
        except ValidationError as e:
            errors.append(e)
        except Exception as e:
            errors.append(ValidationError(str(e)))

    if errors:
        raise CompositeValidationError(
            _format_error("all_validators_failed", custom_messages=messages),
            errors=errors,
        )


def validate_any(
    value: Any,
    validators: list[ValidatorFunction],
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that value passes AT LEAST ONE of the provided validators."""
    messages = {**COMPOSITE_ERROR_MESSAGES, **(custom_messages or {})}
    errors = []

    for validator in validators:
        try:
            validator(value)
            return  # Success - at least one validator passed
        except ValidationError as e:
            errors.append(e)
        except Exception as e:
            errors.append(ValidationError(str(e)))

    # All validators failed
    raise CompositeValidationError(
        _format_error("any_validator_failed", custom_messages=messages), errors=errors
    )


def conditional_validator(
    condition: ConditionalValidator,
    validator: ValidatorFunction,
    custom_messages: dict[str, str] | None = None,
) -> ValidatorFunction:
    """Create a validator that only runs if condition is met."""
    messages = {**COMPOSITE_ERROR_MESSAGES, **(custom_messages or {})}

    def conditional_validate(value: Any) -> None:
        try:
            if condition(value):
                validator(value)
        except Exception as e:
            raise ValidationError(
                _format_error(
                    "conditional_failed",
                    {"condition": str(condition)},
                    custom_messages=messages,
                )
            ) from e

    return conditional_validate


def create_schema_validator(
    schema: dict[str, ValidatorFunction | list[ValidatorFunction]],
    custom_messages: dict[str, str] | None = None,
) -> ValidatorFunction:
    """Create a validator for dictionary schemas."""
    messages = {**COMPOSITE_ERROR_MESSAGES, **(custom_messages or {})}

    def schema_validate(value: Any) -> None:
        if not isinstance(value, dict):
            raise ValidationError("Value must be a dictionary")

        errors = []

        for field, field_validators in schema.items():
            if field not in value:
                continue

            field_value = value[field]

            # Normalize to list of validators
            if not isinstance(field_validators, list):
                field_validators = [field_validators]

            for validator in field_validators:
                try:
                    validator(field_value)
                except ValidationError as e:
                    errors.append(
                        ValidationError(
                            _format_error(
                                "field_validation_failed",
                                {"field": field, "error": str(e)},
                                custom_messages=messages,
                            ),
                            field=field,
                        )
                    )
                except Exception as e:
                    errors.append(
                        ValidationError(
                            _format_error(
                                "field_validation_failed",
                                {"field": field, "error": str(e)},
                                custom_messages=messages,
                            ),
                            field=field,
                        )
                    )

        if errors:
            raise CompositeValidationError(
                _format_error("schema_validation_failed", custom_messages=messages),
                errors=errors,
            )

    return schema_validate


def dependent_fields_validator(
    primary_field: str,
    dependent_fields: list[str],
    custom_messages: dict[str, str] | None = None,
) -> ValidatorFunction:
    """Create validator for dependent fields (if A is present, B must be present)."""
    messages = {**COMPOSITE_ERROR_MESSAGES, **(custom_messages or {})}

    def validate_dependencies(value: Any) -> None:
        if not isinstance(value, dict):
            raise ValidationError("Value must be a dictionary")

        if primary_field in value:
            for dep_field in dependent_fields:
                if dep_field not in value:
                    raise ValidationError(
                        _format_error(
                            "dependent_field_missing",
                            {"field": dep_field, "dependent_field": primary_field},
                            custom_messages=messages,
                        )
                    )

    return validate_dependencies


def mutually_exclusive_validator(
    fields: list[str], custom_messages: dict[str, str] | None = None
) -> ValidatorFunction:
    """Create validator for mutually exclusive fields."""
    messages = {**COMPOSITE_ERROR_MESSAGES, **(custom_messages or {})}

    def validate_mutual_exclusion(value: Any) -> None:
        if not isinstance(value, dict):
            raise ValidationError("Value must be a dictionary")

        present_fields = [field for field in fields if field in value]

        if len(present_fields) > 1:
            raise ValidationError(
                _format_error(
                    "mutually_exclusive_fields",
                    {"fields": present_fields},
                    custom_messages=messages,
                )
            )

    return validate_mutual_exclusion


def at_least_one_validator(
    fields: list[str], custom_messages: dict[str, str] | None = None
) -> ValidatorFunction:
    """Create validator requiring at least one of the specified fields."""
    messages = {**COMPOSITE_ERROR_MESSAGES, **(custom_messages or {})}

    def validate_at_least_one(value: Any) -> None:
        if not isinstance(value, dict):
            raise ValidationError("Value must be a dictionary")

        present_fields = [field for field in fields if field in value]

        if not present_fields:
            raise ValidationError(
                _format_error(
                    "at_least_one_required",
                    {"fields": fields},
                    custom_messages=messages,
                )
            )

    return validate_at_least_one


def create_validation_pipeline(
    validators: list[ValidatorFunction],
    stop_on_first_error: bool = True,
    custom_messages: dict[str, str] | None = None,
) -> ValidatorFunction:
    """Create a validation pipeline that runs validators in sequence."""
    messages = {**COMPOSITE_ERROR_MESSAGES, **(custom_messages or {})}

    def pipeline_validate(value: Any) -> None:
        errors = []

        for step, validator in enumerate(validators):
            try:
                validator(value)
            except ValidationError as e:
                error = ValidationError(
                    _format_error(
                        "pipeline_failed",
                        {"step": step + 1, "error": str(e)},
                        custom_messages=messages,
                    )
                )

                if stop_on_first_error:
                    raise error from e
                errors.append(error)
            except Exception as e:
                error = ValidationError(
                    _format_error(
                        "pipeline_failed",
                        {"step": step + 1, "error": str(e)},
                        custom_messages=messages,
                    )
                )

                if stop_on_first_error:
                    raise error from e
                errors.append(error)

        if errors:
            raise CompositeValidationError(
                f"Pipeline validation failed with {len(errors)} errors", errors=errors
            )

    return pipeline_validate


def create_custom_combination_validator(
    validation_logic: Callable[[Any], bool],
    error_message: str,
    custom_messages: dict[str, str] | None = None,
) -> ValidatorFunction:
    """Create a custom validator based on arbitrary logic."""

    def custom_validate(value: Any) -> None:
        try:
            if not validation_logic(value):
                raise ValidationError(error_message)
        except ValidationError:
            raise
        except Exception as e:
            raise ValidationError(f"Custom validation failed: {e!s}") from e

    return custom_validate


def chain_validators(*validators: ValidatorFunction) -> ValidatorFunction:
    """Chain multiple validators into a single validator function."""

    def chained_validate(value: Any) -> None:
        for validator in validators:
            validator(value)

    return chained_validate


def optional_validator(
    validator: ValidatorFunction,
    none_allowed: bool = True,
    empty_string_allowed: bool = False,
) -> ValidatorFunction:
    """Make a validator optional (skip validation for None or empty values)."""

    def optional_validate(value: Any) -> None:
        # Skip validation for None
        if value is None and none_allowed:
            return

        # Skip validation for empty string if allowed
        if isinstance(value, str) and value == "" and empty_string_allowed:
            return

        # Otherwise, run the validator
        validator(value)

    return optional_validate


def create_type_switch_validator(
    type_validators: dict[type, ValidatorFunction],
    default_validator: ValidatorFunction | None = None,
    custom_messages: dict[str, str] | None = None,
) -> ValidatorFunction:
    """Create a validator that switches based on value type."""

    def type_switch_validate(value: Any) -> None:
        value_type = type(value)

        # Find exact type match first
        if value_type in type_validators:
            type_validators[value_type](value)
            return

        # Find matching base type
        for type_key, validator in type_validators.items():
            if isinstance(value, type_key):
                validator(value)
                return

        # Use default validator if no type match
        if default_validator:
            default_validator(value)
        else:
            raise ValidationError(f"No validator found for type: {value_type.__name__}")

    return type_switch_validate


def create_value_switch_validator(
    value_validators: dict[Any, ValidatorFunction],
    default_validator: ValidatorFunction | None = None,
    custom_messages: dict[str, str] | None = None,
) -> ValidatorFunction:
    """Create a validator that switches based on value content."""

    def value_switch_validate(value: Any) -> None:
        if value in value_validators:
            value_validators[value](value)
        elif default_validator:
            default_validator(value)
        else:
            raise ValidationError(f"No validator found for value: {value}")

    return value_switch_validate


# Async versions for consistency
async def validate_all_async(
    value: Any,
    validators: list[ValidatorFunction],
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_all."""
    validate_all(value, validators, custom_messages)


async def validate_any_async(
    value: Any,
    validators: list[ValidatorFunction],
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_any."""
    validate_any(value, validators, custom_messages)


def create_async_schema_validator(
    schema: dict[str, ValidatorFunction | list[ValidatorFunction]],
    custom_messages: dict[str, str] | None = None,
) -> Callable[[Any], Awaitable[None]]:
    """Create an async validator for dictionary schemas."""
    sync_validator = create_schema_validator(schema, custom_messages)

    async def async_schema_validate(value: Any) -> None:
        sync_validator(value)

    return async_schema_validate


# Decorator for creating reusable validators
def validator(
    name: str | None = None, custom_messages: dict[str, str] | None = None
) -> Callable[[Callable[[Any], bool]], ValidatorWithName]:
    """Decorator to create reusable validator functions."""

    def decorator(func: Callable[[Any], bool]) -> ValidatorWithName:
        validator_name = name or func.__name__

        @functools.wraps(func)
        def wrapper(value: Any) -> None:
            try:
                if not func(value):
                    raise ValidationError(f"Validation failed: {validator_name}")
            except ValidationError:
                raise
            except Exception as e:
                raise ValidationError(
                    f"Validator '{validator_name}' failed: {e!s}"
                ) from e

        # Set the validator_name attribute dynamically for introspection
        wrapper.validator_name = validator_name  # type: ignore[attr-defined]
        # The type ignore is needed because we're dynamically adding an attribute
        # to a function object, which is a common pattern for decorators
        return cast("ValidatorWithName", wrapper)

    return decorator
