"""Tests for composite validation utilities."""
# mypy: disable-error-code=arg-type

from collections.abc import Callable
from typing import Any, cast

import pytest

from pattern_stack.atoms.validators.composite import (
    CompositeValidationError,
    at_least_one_validator,
    chain_validators,
    conditional_validator,
    create_async_schema_validator,
    create_custom_combination_validator,
    create_schema_validator,
    create_type_switch_validator,
    create_validation_pipeline,
    create_value_switch_validator,
    dependent_fields_validator,
    mutually_exclusive_validator,
    optional_validator,
    validate_all,
    validate_all_async,
    validate_any,
    validate_any_async,
    validator,
)
from pattern_stack.atoms.validators.string import ValidationError


def as_validators(*funcs: Callable[[Any], None]) -> list[Callable[[Any], None]]:
    """Helper to cast validator functions to correct type."""
    return cast("list[Callable[[Any], None]]", list(funcs))


def as_schema(
    schema: dict[str, Any],
) -> dict[str, Callable[[Any], None] | list[Callable[[Any], None]]]:
    """Helper to cast schema dictionary to correct type."""
    return cast(
        "dict[str, Callable[[Any], None] | list[Callable[[Any], None]]]", schema
    )


class TestCompositeValidationError:
    """Test CompositeValidationError class."""

    def test_composite_validation_error_creation(self) -> None:
        """Test CompositeValidationError creation."""
        error = CompositeValidationError("Test message")
        assert str(error) == "Test message"
        assert error.errors == []

    def test_composite_validation_error_with_errors(self) -> None:
        """Test CompositeValidationError with nested errors."""
        nested_errors = [ValidationError("Error 1"), ValidationError("Error 2")]
        error = CompositeValidationError("Main message", errors=nested_errors)
        assert str(error) == "Main message"
        assert len(error.errors) == 2
        assert str(error.errors[0]) == "Error 1"
        assert str(error.errors[1]) == "Error 2"


class TestValidateAll:
    """Test validate_all function."""

    def test_validate_all_success(self) -> None:
        """Test successful validate_all."""

        def is_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        def is_integer(x: Any) -> None:
            if not isinstance(x, int):
                raise ValidationError("Must be integer")

        validators = [is_positive, is_integer]
        validate_all(5, validators)  # Should not raise

    def test_validate_all_failure_single_validator(self) -> None:
        """Test validate_all failure with single validator."""

        def is_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        def is_integer(x: Any) -> None:
            if not isinstance(x, int):
                raise ValidationError("Must be integer")

        validators = [is_positive, is_integer]

        with pytest.raises(CompositeValidationError) as exc_info:
            validate_all(-5, validators)
        assert "All validation conditions must be met" in str(exc_info.value)
        assert len(exc_info.value.errors) == 1
        assert "Must be positive" in str(exc_info.value.errors[0])

    def test_validate_all_failure_multiple_validators(self) -> None:
        """Test validate_all failure with multiple validators."""

        def is_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        validators = [is_positive, is_string]

        with pytest.raises(CompositeValidationError) as exc_info:
            validate_all(-5, validators)
        assert "All validation conditions must be met" in str(exc_info.value)
        assert len(exc_info.value.errors) == 2

    def test_validate_all_with_generic_exception(self) -> None:
        """Test validate_all with non-ValidationError exception."""

        def raise_generic_error(x: Any) -> None:
            raise ValueError("Generic error")

        validators = [raise_generic_error]

        with pytest.raises(CompositeValidationError) as exc_info:
            validate_all(5, validators)
        assert len(exc_info.value.errors) == 1
        assert "Generic error" in str(exc_info.value.errors[0])

    def test_validate_all_custom_messages(self) -> None:
        """Test validate_all with custom messages."""

        def always_fail(x: Any) -> None:
            raise ValidationError("Always fails")

        custom_messages = {"all_validators_failed": "Custom all failed message"}
        validators = [always_fail]

        with pytest.raises(CompositeValidationError) as exc_info:
            validate_all(5, validators, custom_messages=custom_messages)
        assert "Custom all failed message" in str(exc_info.value)


class TestValidateAny:
    """Test validate_any function."""

    def test_validate_any_success_first_validator(self) -> None:
        """Test successful validate_any with first validator passing."""

        def is_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        validators = [is_positive, is_string]
        validate_any(5, validators)  # Should not raise (first validator passes)

    def test_validate_any_success_second_validator(self) -> None:
        """Test successful validate_any with second validator passing."""

        def is_negative(x: Any) -> None:
            if x >= 0:
                raise ValidationError("Must be negative")

        def is_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        validators = [is_negative, is_positive]
        validate_any(5, validators)  # Should not raise (second validator passes)

    def test_validate_any_failure_all_fail(self) -> None:
        """Test validate_any failure when all validators fail."""

        def is_negative(x: Any) -> None:
            if x >= 0:
                raise ValidationError("Must be negative")

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        validators = [is_negative, is_string]

        with pytest.raises(CompositeValidationError) as exc_info:
            validate_any(5, validators)
        assert "At least one validation condition must be met" in str(exc_info.value)
        assert len(exc_info.value.errors) == 2

    def test_validate_any_with_generic_exception(self) -> None:
        """Test validate_any with non-ValidationError exception."""

        def raise_generic_error(x: Any) -> None:
            raise ValueError("Generic error")

        def always_fail(x: Any) -> None:
            raise ValidationError("Always fails")

        validators = [raise_generic_error, always_fail]

        with pytest.raises(CompositeValidationError) as exc_info:
            validate_any(5, validators)
        assert len(exc_info.value.errors) == 2

    def test_validate_any_custom_messages(self) -> None:
        """Test validate_any with custom messages."""

        def always_fail(x: Any) -> None:
            raise ValidationError("Always fails")

        custom_messages = {"any_validator_failed": "Custom any failed message"}
        validators = [always_fail, always_fail]

        with pytest.raises(CompositeValidationError) as exc_info:
            validate_any(5, validators, custom_messages=custom_messages)
        assert "Custom any failed message" in str(exc_info.value)


class TestConditionalValidator:
    """Test conditional_validator function."""

    def test_conditional_validator_condition_true(self) -> None:
        """Test conditional validator when condition is true."""

        def is_positive_condition(x: Any) -> bool:
            return bool(x > 0)

        def must_be_even(x: Any) -> None:
            if x % 2 != 0:
                raise ValidationError("Must be even")

        validator_func = conditional_validator(is_positive_condition, must_be_even)

        # Should validate when condition is true and validation passes
        validator_func(4)  # Positive and even - should not raise

        # Should fail when condition is true and validation fails
        with pytest.raises(ValidationError):
            validator_func(3)  # Positive but odd - should raise

    def test_conditional_validator_condition_false(self) -> None:
        """Test conditional validator when condition is false."""

        def is_positive_condition(x: Any) -> bool:
            return bool(x > 0)

        def must_be_even(x: Any) -> None:
            if x % 2 != 0:
                raise ValidationError("Must be even")

        validator_func = conditional_validator(is_positive_condition, must_be_even)

        # Should not validate when condition is false
        validator_func(-3)  # Negative and odd - should not raise (condition false)

    def test_conditional_validator_condition_exception(self) -> None:
        """Test conditional validator when condition raises exception."""

        def failing_condition(x: Any) -> bool:
            raise ValueError("Condition failed")

        def dummy_validator(x: Any) -> None:
            pass

        validator_func = conditional_validator(failing_condition, dummy_validator)

        with pytest.raises(ValidationError) as exc_info:
            validator_func(5)
        assert "Conditional validation failed" in str(exc_info.value)

    def test_conditional_validator_custom_messages(self) -> None:
        """Test conditional validator with custom messages."""

        def failing_condition(x: Any) -> bool:
            raise ValueError("Condition failed")

        def dummy_validator(x: Any) -> None:
            pass

        custom_messages = {
            "conditional_failed": "Custom conditional error: {condition}"
        }
        validator_func = conditional_validator(
            failing_condition, dummy_validator, custom_messages
        )

        with pytest.raises(ValidationError) as exc_info:
            validator_func(5)
        assert "Custom conditional error" in str(exc_info.value)


class TestCreateSchemaValidator:
    """Test create_schema_validator function."""

    def test_schema_validator_success(self) -> None:
        """Test successful schema validation."""

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        def is_positive_int(x: Any) -> None:
            if not isinstance(x, int) or x <= 0:
                raise ValidationError("Must be positive integer")

        schema = {"name": is_string, "age": is_positive_int}

        validator_func = create_schema_validator(schema)

        valid_data = {"name": "John", "age": 30, "extra": "allowed"}
        validator_func(valid_data)  # Should not raise

    def test_schema_validator_missing_field(self) -> None:
        """Test schema validation with missing field (should pass)."""

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        schema = {"name": is_string}
        validator_func = create_schema_validator(schema)

        # Missing fields are allowed by default
        validator_func({"other": "value"})  # Should not raise

    def test_schema_validator_field_validation_failure(self) -> None:
        """Test schema validation with field validation failure."""

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        def is_positive_int(x: Any) -> None:
            if not isinstance(x, int) or x <= 0:
                raise ValidationError("Must be positive integer")

        schema = {"name": is_string, "age": is_positive_int}

        validator_func = create_schema_validator(schema)

        invalid_data = {"name": 123, "age": -5}
        with pytest.raises(CompositeValidationError) as exc_info:
            validator_func(invalid_data)
        assert "Schema validation failed" in str(exc_info.value)
        assert len(exc_info.value.errors) == 2

        # Check that field information is preserved
        field_errors = [err for err in exc_info.value.errors if hasattr(err, "field")]
        assert len(field_errors) >= 2

    def test_schema_validator_multiple_validators_per_field(self) -> None:
        """Test schema validation with multiple validators per field."""

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        def min_length_3(x: Any) -> None:
            if len(x) < 3:
                raise ValidationError("Must be at least 3 characters")

        schema = {"name": [is_string, min_length_3]}

        validator_func = create_schema_validator(schema)

        # Valid data
        validator_func({"name": "John"})  # Should not raise

        # Invalid data
        with pytest.raises(CompositeValidationError):
            validator_func({"name": "Jo"})  # Too short

    def test_schema_validator_with_non_dict(self) -> None:
        """Test schema validation with non-dictionary input."""

        def validate_name(x: Any) -> None:
            pass

        schema = {"name": validate_name}
        validator_func = create_schema_validator(schema)

        with pytest.raises(ValidationError) as exc_info:
            validator_func("not a dict")
        assert "must be a dictionary" in str(exc_info.value)

    def test_schema_validator_with_generic_exception(self) -> None:
        """Test schema validation with non-ValidationError exception."""

        def raise_generic_error(x: Any) -> None:
            raise ValueError("Generic error")

        schema = {"field": raise_generic_error}
        validator_func = create_schema_validator(schema)

        with pytest.raises(CompositeValidationError) as exc_info:
            validator_func({"field": "value"})
        assert len(exc_info.value.errors) == 1

    def test_schema_validator_custom_messages(self) -> None:
        """Test schema validation with custom messages."""

        def always_fail(x: Any) -> None:
            raise ValidationError("Always fails")

        schema = {"field": always_fail}
        custom_messages = {
            "schema_validation_failed": "Custom schema failed",
            "field_validation_failed": "Custom field '{field}' failed: {error}",
        }
        validator_func = create_schema_validator(schema, custom_messages)

        with pytest.raises(CompositeValidationError) as exc_info:
            validator_func({"field": "value"})
        assert "Custom schema failed" in str(exc_info.value)


class TestFieldValidators:
    """Test field relationship validators."""

    def test_dependent_fields_validator_success(self) -> None:
        """Test successful dependent fields validation."""
        validator_func = dependent_fields_validator("primary", ["dep1", "dep2"])

        # Primary field not present - should pass
        validator_func({"other": "value"})

        # Primary field present with all dependencies - should pass
        validator_func({"primary": "value", "dep1": "value1", "dep2": "value2"})

    def test_dependent_fields_validator_failure(self) -> None:
        """Test dependent fields validation failure."""
        validator_func = dependent_fields_validator("primary", ["dep1", "dep2"])

        # Primary field present but missing dependency
        with pytest.raises(ValidationError) as exc_info:
            validator_func({"primary": "value", "dep1": "value1"})
        assert "Field 'dep2' is required when 'primary' is provided" in str(
            exc_info.value
        )

    def test_dependent_fields_validator_with_non_dict(self) -> None:
        """Test dependent fields validation with non-dictionary."""
        validator_func = dependent_fields_validator("primary", ["dep1"])

        with pytest.raises(ValidationError) as exc_info:
            validator_func("not a dict")
        assert "must be a dictionary" in str(exc_info.value)

    def test_mutually_exclusive_validator_success(self) -> None:
        """Test successful mutually exclusive validation."""
        validator_func = mutually_exclusive_validator(["field1", "field2", "field3"])

        # No fields present - should pass
        validator_func({"other": "value"})

        # Only one field present - should pass
        validator_func({"field1": "value", "other": "value"})

    def test_mutually_exclusive_validator_failure(self) -> None:
        """Test mutually exclusive validation failure."""
        validator_func = mutually_exclusive_validator(["field1", "field2", "field3"])

        # Multiple exclusive fields present
        with pytest.raises(ValidationError) as exc_info:
            validator_func({"field1": "value1", "field2": "value2"})
        assert "mutually exclusive" in str(exc_info.value)

    def test_mutually_exclusive_validator_with_non_dict(self) -> None:
        """Test mutually exclusive validation with non-dictionary."""
        validator_func = mutually_exclusive_validator(["field1", "field2"])

        with pytest.raises(ValidationError) as exc_info:
            validator_func("not a dict")
        assert "must be a dictionary" in str(exc_info.value)

    def test_at_least_one_validator_success(self) -> None:
        """Test successful at least one validation."""
        validator_func = at_least_one_validator(["field1", "field2", "field3"])

        # One field present - should pass
        validator_func({"field1": "value"})

        # Multiple fields present - should pass
        validator_func({"field1": "value1", "field2": "value2"})

    def test_at_least_one_validator_failure(self) -> None:
        """Test at least one validation failure."""
        validator_func = at_least_one_validator(["field1", "field2", "field3"])

        # No required fields present
        with pytest.raises(ValidationError) as exc_info:
            validator_func({"other": "value"})
        assert "At least one of the following fields is required" in str(exc_info.value)

    def test_at_least_one_validator_with_non_dict(self) -> None:
        """Test at least one validation with non-dictionary."""
        validator_func = at_least_one_validator(["field1", "field2"])

        with pytest.raises(ValidationError) as exc_info:
            validator_func("not a dict")
        assert "must be a dictionary" in str(exc_info.value)


class TestValidationPipeline:
    """Test create_validation_pipeline function."""

    def test_validation_pipeline_success(self) -> None:
        """Test successful validation pipeline."""

        def step1(x: Any) -> None:
            if not isinstance(x, int):
                raise ValidationError("Must be integer")

        def step2(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        def step3(x: Any) -> None:
            if x % 2 != 0:
                raise ValidationError("Must be even")

        pipeline = create_validation_pipeline([step1, step2, step3])
        pipeline(4)  # Should not raise

    def test_validation_pipeline_failure_stop_on_first(self) -> None:
        """Test validation pipeline failure with stop on first error."""

        def step1(x: Any) -> None:
            if not isinstance(x, int):
                raise ValidationError("Must be integer")

        def step2(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        def step3(x: Any) -> None:
            if x % 2 != 0:
                raise ValidationError("Must be even")

        pipeline = create_validation_pipeline(
            [step1, step2, step3], stop_on_first_error=True
        )

        with pytest.raises(ValidationError) as exc_info:
            pipeline(-3)  # Fails step 2, should stop there
        assert "Validation pipeline failed at step 2" in str(exc_info.value)
        assert "Must be positive" in str(exc_info.value)

    def test_validation_pipeline_failure_collect_all_errors(self) -> None:
        """Test validation pipeline collecting all errors."""

        def step1(x: Any) -> None:
            if x < 0:
                raise ValidationError("Must be non-negative")

        def step2(x: Any) -> None:
            if x % 2 != 0:
                raise ValidationError("Must be even")

        def step3(x: Any) -> None:
            if x > 10:
                raise ValidationError("Must be <= 10")

        pipeline = create_validation_pipeline(
            [step1, step2, step3], stop_on_first_error=False
        )

        with pytest.raises(CompositeValidationError) as exc_info:
            pipeline(-3)  # Fails step 1 and 2
        assert "Pipeline validation failed with" in str(exc_info.value)
        assert len(exc_info.value.errors) >= 1

    def test_validation_pipeline_with_generic_exception(self) -> None:
        """Test validation pipeline with non-ValidationError exception."""

        def step1(x: Any) -> None:
            raise ValueError("Generic error")

        pipeline = create_validation_pipeline([step1])

        with pytest.raises(ValidationError) as exc_info:
            pipeline(5)
        assert "Validation pipeline failed at step 1" in str(exc_info.value)

    def test_validation_pipeline_generic_exception_collect_errors(self) -> None:
        """Test validation pipeline with generic exception when collecting errors."""

        def step1(x: Any) -> None:
            raise ValueError("Generic error")

        def step2(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        pipeline = create_validation_pipeline([step1, step2], stop_on_first_error=False)

        with pytest.raises(CompositeValidationError) as exc_info:
            pipeline(-5)  # Will trigger both errors
        assert "Pipeline validation failed with" in str(exc_info.value)
        assert len(exc_info.value.errors) >= 1


class TestCustomCombinationValidator:
    """Test create_custom_combination_validator function."""

    def test_custom_combination_validator_success(self) -> None:
        """Test successful custom combination validation."""

        def is_even_positive(x: Any) -> bool:
            return isinstance(x, int) and x > 0 and x % 2 == 0

        validator_func = create_custom_combination_validator(
            is_even_positive, "Must be positive even integer"
        )

        validator_func(4)  # Should not raise

    def test_custom_combination_validator_failure(self) -> None:
        """Test custom combination validation failure."""

        def is_even_positive(x: Any) -> bool:
            return isinstance(x, int) and x > 0 and x % 2 == 0

        validator_func = create_custom_combination_validator(
            is_even_positive, "Must be positive even integer"
        )

        with pytest.raises(ValidationError) as exc_info:
            validator_func(3)  # Odd number
        assert "Must be positive even integer" in str(exc_info.value)

    def test_custom_combination_validator_logic_exception(self) -> None:
        """Test custom combination validator with exception in logic."""

        def failing_logic(x: Any) -> bool:
            raise ValueError("Logic failed")

        validator_func = create_custom_combination_validator(
            failing_logic, "Should not see this message"
        )

        with pytest.raises(ValidationError) as exc_info:
            validator_func(5)
        assert "Custom validation failed" in str(exc_info.value)
        assert "Logic failed" in str(exc_info.value)


class TestChainValidators:
    """Test chain_validators function."""

    def test_chain_validators_success(self) -> None:
        """Test successful validator chaining."""

        def is_integer(x: Any) -> None:
            if not isinstance(x, int):
                raise ValidationError("Must be integer")

        def is_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        def is_even(x: Any) -> None:
            if x % 2 != 0:
                raise ValidationError("Must be even")

        chained = chain_validators(is_integer, is_positive, is_even)
        chained(4)  # Should not raise

    def test_chain_validators_failure(self) -> None:
        """Test validator chaining failure."""

        def is_integer(x: Any) -> None:
            if not isinstance(x, int):
                raise ValidationError("Must be integer")

        def is_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        chained = chain_validators(is_integer, is_positive)

        with pytest.raises(ValidationError) as exc_info:
            chained(-5)  # Fails second validator
        assert "Must be positive" in str(exc_info.value)


class TestOptionalValidator:
    """Test optional_validator function."""

    def test_optional_validator_with_none(self) -> None:
        """Test optional validator with None value."""

        def must_be_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        optional = optional_validator(must_be_string)
        optional(None)  # Should not raise

    def test_optional_validator_with_empty_string(self) -> None:
        """Test optional validator with empty string."""

        def min_length_5(x: Any) -> None:
            if len(x) < 5:
                raise ValidationError("Must be at least 5 characters")

        # Allow empty strings
        optional = optional_validator(min_length_5, empty_string_allowed=True)
        optional("")  # Should not raise

        # Don't allow empty strings
        optional_strict = optional_validator(min_length_5, empty_string_allowed=False)
        with pytest.raises(ValidationError):
            optional_strict("")

    def test_optional_validator_with_valid_value(self) -> None:
        """Test optional validator with valid value."""

        def must_be_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        optional = optional_validator(must_be_positive)
        optional(5)  # Should not raise

    def test_optional_validator_with_invalid_value(self) -> None:
        """Test optional validator with invalid value."""

        def must_be_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        optional = optional_validator(must_be_positive)

        with pytest.raises(ValidationError):
            optional(-5)

    def test_optional_validator_none_not_allowed(self) -> None:
        """Test optional validator when None is not allowed."""

        def must_be_positive(x: Any) -> None:
            if x is None or x <= 0:
                raise ValidationError("Must be positive non-None value")

        optional = optional_validator(must_be_positive, none_allowed=False)

        with pytest.raises(ValidationError):
            optional(None)


class TestTypeSwitchValidator:
    """Test create_type_switch_validator function."""

    def test_type_switch_validator_exact_match(self) -> None:
        """Test type switch validator with exact type match."""

        def validate_int(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Integer must be positive")

        def validate_str(x: Any) -> None:
            if len(x) == 0:
                raise ValidationError("String must not be empty")

        type_validators = {int: validate_int, str: validate_str}

        switch_validator = create_type_switch_validator(type_validators)

        switch_validator(5)  # Should not raise
        switch_validator("hello")  # Should not raise

    def test_type_switch_validator_inheritance_match(self) -> None:
        """Test type switch validator with inheritance matching."""

        def validate_number(x: Any) -> None:
            if x.value < 0:
                raise ValidationError("Number must be non-negative")

        # Test inheritance matching using a parent class
        class BaseNumber:
            def __init__(self, value: int) -> None:
                self.value = value

        class ChildNumber(BaseNumber):
            pass

        type_validators = {
            BaseNumber: validate_number,
        }

        switch_validator = create_type_switch_validator(type_validators)

        # Test inheritance matching
        child_instance = ChildNumber(5)
        switch_validator(child_instance)  # Should match BaseNumber validator

    def test_type_switch_validator_no_match_with_default(self) -> None:
        """Test type switch validator with no match but default validator."""

        def validate_int(x: Any) -> None:
            pass

        def default_validator(x: Any) -> None:
            raise ValidationError("Unsupported type with default")

        type_validators = {int: validate_int}

        switch_validator = create_type_switch_validator(
            type_validators, default_validator=default_validator
        )

        with pytest.raises(ValidationError) as exc_info:
            switch_validator("string")  # No validator for str, use default
        assert "Unsupported type with default" in str(exc_info.value)

    def test_type_switch_validator_no_match_no_default(self) -> None:
        """Test type switch validator with no match and no default."""

        def validate_int(x: Any) -> None:
            pass

        type_validators = {int: validate_int}

        switch_validator = create_type_switch_validator(type_validators)

        with pytest.raises(ValidationError) as exc_info:
            switch_validator("string")  # No validator for str
        assert "No validator found for type: str" in str(exc_info.value)


class TestValueSwitchValidator:
    """Test create_value_switch_validator function."""

    def test_value_switch_validator_exact_match(self) -> None:
        """Test value switch validator with exact value match."""

        def validate_admin(x: Any) -> None:
            # Additional validation for admin role
            pass

        def validate_user(x: Any) -> None:
            # Additional validation for user role
            pass

        value_validators = {"admin": validate_admin, "user": validate_user}

        switch_validator = create_value_switch_validator(value_validators)

        switch_validator("admin")  # Should not raise
        switch_validator("user")  # Should not raise

    def test_value_switch_validator_no_match_with_default(self) -> None:
        """Test value switch validator with no match but default validator."""

        def validate_known(x: Any) -> None:
            pass

        def validate_unknown(x: Any) -> None:
            raise ValidationError("Unknown value with default")

        value_validators = {"known": validate_known}

        switch_validator = create_value_switch_validator(
            value_validators, default_validator=validate_unknown
        )

        with pytest.raises(ValidationError) as exc_info:
            switch_validator("unknown")
        assert "Unknown value with default" in str(exc_info.value)

    def test_value_switch_validator_no_match_no_default(self) -> None:
        """Test value switch validator with no match and no default."""

        def validate_known(x: Any) -> None:
            pass

        value_validators = {"known": validate_known}

        switch_validator = create_value_switch_validator(value_validators)

        with pytest.raises(ValidationError) as exc_info:
            switch_validator("unknown")
        assert "No validator found for value: unknown" in str(exc_info.value)


class TestAsyncValidators:
    """Test async validator functions."""

    @pytest.mark.asyncio
    async def test_validate_all_async_success(self) -> None:
        """Test successful async validate_all."""

        def is_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        validators = [is_positive]
        await validate_all_async(5, validators)  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_all_async_failure(self) -> None:
        """Test async validate_all failure."""

        def is_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        validators = [is_positive]

        with pytest.raises(CompositeValidationError):
            await validate_all_async(-5, validators)

    @pytest.mark.asyncio
    async def test_validate_any_async_success(self) -> None:
        """Test successful async validate_any."""

        def is_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        validators = [is_positive]
        await validate_any_async(5, validators)  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_any_async_failure(self) -> None:
        """Test async validate_any failure."""

        def always_fail(x: Any) -> None:
            raise ValidationError("Always fails")

        validators = [always_fail]

        with pytest.raises(CompositeValidationError):
            await validate_any_async(5, validators)

    @pytest.mark.asyncio
    async def test_create_async_schema_validator_success(self) -> None:
        """Test successful async schema validation."""

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        schema = {"name": is_string}
        async_validator = create_async_schema_validator(schema)

        await async_validator({"name": "John"})  # Should not raise

    @pytest.mark.asyncio
    async def test_create_async_schema_validator_failure(self) -> None:
        """Test async schema validation failure."""

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        schema = {"name": is_string}
        async_validator = create_async_schema_validator(schema)

        with pytest.raises(CompositeValidationError):
            await async_validator({"name": 123})


class TestValidatorDecorator:
    """Test validator decorator."""

    def test_validator_decorator_success(self) -> None:
        """Test successful validator decorator."""

        @validator("is_even")
        def is_even(x: Any) -> bool:
            return bool(x % 2 == 0)

        is_even(4)  # Should not raise

    def test_validator_decorator_failure(self) -> None:
        """Test validator decorator failure."""

        @validator("is_even")
        def is_even(x: Any) -> bool:
            return bool(x % 2 == 0)

        with pytest.raises(ValidationError) as exc_info:
            is_even(3)
        assert "Validation failed: is_even" in str(exc_info.value)

    def test_validator_decorator_with_name(self) -> None:
        """Test validator decorator with custom name."""

        @validator("custom_even_check")
        def check_even(x: Any) -> bool:
            return bool(x % 2 == 0)

        with pytest.raises(ValidationError) as exc_info:
            check_even(3)
        assert "Validation failed: custom_even_check" in str(exc_info.value)

    def test_validator_decorator_function_name_preserved(self) -> None:
        """Test that validator decorator preserves function attributes."""

        @validator("is_positive")
        def is_positive(x: Any) -> bool:
            return bool(x > 0)

        assert hasattr(is_positive, "validator_name")
        assert is_positive.validator_name == "is_positive"

    def test_validator_decorator_with_exception_in_logic(self) -> None:
        """Test validator decorator when logic raises exception."""

        @validator("will_fail")
        def will_fail(x: Any) -> bool:
            raise ValueError("Logic error")

        with pytest.raises(ValidationError) as exc_info:
            will_fail(5)
        assert "Validator 'will_fail' failed" in str(exc_info.value)
        assert "Logic error" in str(exc_info.value)

    def test_validator_decorator_validation_error_passthrough(self) -> None:
        """Test that validator decorator passes through ValidationError."""

        @validator("custom_validator")
        def custom_validator(x: Any) -> bool:
            if x < 0:
                raise ValidationError("Custom validation error")
            return True

        with pytest.raises(ValidationError) as exc_info:
            custom_validator(-1)
        assert "Custom validation error" in str(exc_info.value)


class TestCustomMessages:
    """Test custom error messages across all composite validators."""

    def test_validate_all_custom_messages(self) -> None:
        """Test validate_all with custom messages."""

        def always_fail(x: Any) -> None:
            raise ValidationError("Always fails")

        custom_messages = {"all_validators_failed": "Custom: All must pass"}

        with pytest.raises(CompositeValidationError) as exc_info:
            validate_all(5, [always_fail], custom_messages=custom_messages)
        assert "Custom: All must pass" in str(exc_info.value)

    def test_validate_any_custom_messages(self) -> None:
        """Test validate_any with custom messages."""

        def always_fail(x: Any) -> None:
            raise ValidationError("Always fails")

        custom_messages = {"any_validator_failed": "Custom: At least one must pass"}

        with pytest.raises(CompositeValidationError) as exc_info:
            validate_any(5, [always_fail], custom_messages=custom_messages)
        assert "Custom: At least one must pass" in str(exc_info.value)

    def test_conditional_validator_custom_messages(self) -> None:
        """Test conditional validator with custom messages."""

        def failing_condition(x: Any) -> bool:
            raise ValueError("Condition error")

        def dummy_validator(x: Any) -> None:
            pass

        custom_messages = {"conditional_failed": "Custom conditional: {condition}"}
        validator_func = conditional_validator(
            failing_condition, dummy_validator, custom_messages
        )

        with pytest.raises(ValidationError) as exc_info:
            validator_func(5)
        assert "Custom conditional" in str(exc_info.value)


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_empty_validator_lists(self) -> None:
        """Test with empty validator lists."""
        # validate_all with empty list should succeed
        validate_all("any_value", [])

        # validate_any with empty list should fail (no validators to satisfy)
        with pytest.raises(CompositeValidationError):
            validate_any("any_value", [])

    def test_single_validator_lists(self) -> None:
        """Test with single validator in lists."""

        def is_positive(x: Any) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        # Single validator in validate_all
        validate_all(5, [is_positive])

        # Single validator in validate_any
        validate_any(5, [is_positive])

    def test_none_values_in_various_contexts(self) -> None:
        """Test None values in various validation contexts."""

        # Schema validation with None value
        def allow_none(x: Any) -> None:
            pass  # Accept anything including None

        schema = {"field": allow_none}
        validator_func = create_schema_validator(schema)
        validator_func({"field": None})  # Should not raise

    def test_complex_nested_validation_scenarios(self) -> None:
        """Test complex nested validation scenarios."""

        def is_positive_int(x: Any) -> None:
            if not isinstance(x, int) or x <= 0:
                raise ValidationError("Must be positive integer")

        def is_non_empty_string(x: Any) -> None:
            if not isinstance(x, str) or len(x) == 0:
                raise ValidationError("Must be non-empty string")

        def validate_string_list(x: Any) -> None:
            if not isinstance(x, list):
                raise ValidationError("Must be a list")
            for item in x:
                if not isinstance(item, str):
                    raise ValidationError("All items must be strings")

        # Create a complex schema with multiple validators per field
        schema = {
            "id": is_positive_int,
            "name": is_non_empty_string,
            "tags": validate_string_list,
        }

        # This tests the interaction between schema validation and other validators
        validator_func = create_schema_validator(schema)

        valid_data = {"id": 123, "name": "Test Name", "tags": ["tag1", "tag2"]}

        # This should not raise
        validator_func(valid_data)
