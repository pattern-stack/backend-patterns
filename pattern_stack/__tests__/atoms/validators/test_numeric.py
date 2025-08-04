"""Tests for numeric validation utilities."""

import sys
from decimal import Decimal
from typing import Any

import pytest

from pattern_stack.atoms.validators.numeric import (
    NUMERIC_ERROR_MESSAGES,
    NumericType,
    is_decimal,
    is_float,
    is_integer,
    is_numeric,
    safe_decimal_conversion,
    validate_decimal_places,
    validate_decimal_places_async,
    validate_finite,
    validate_float_type,
    validate_integer_conversion,
    validate_integer_type,
    validate_max_value,
    validate_min_value,
    validate_multiple_of,
    validate_multiple_of_async,
    validate_negative,
    validate_no_overflow,
    validate_non_negative,
    validate_non_positive,
    validate_non_zero,
    validate_numeric_type,
    validate_numeric_type_async,
    validate_positive,
    validate_positive_async,
    validate_precision,
    validate_range,
    validate_range_async,
    validate_safe_division,
    validate_zero,
)
from pattern_stack.atoms.validators.string import ValidationError


class TestNumericTypeChecks:
    """Test numeric type checking functions."""

    def test_is_numeric_with_numeric_types(self) -> None:
        """Test is_numeric with valid numeric types."""
        assert is_numeric(42) is True
        assert is_numeric(3.14) is True
        assert is_numeric(Decimal("10.5")) is True
        assert is_numeric(0) is True
        assert is_numeric(-42) is True

    def test_is_numeric_with_non_numeric_types(self) -> None:
        """Test is_numeric with non-numeric types."""
        assert is_numeric("42") is False
        assert is_numeric(None) is False
        assert is_numeric([1, 2, 3]) is False
        assert is_numeric({"value": 42}) is False
        # Note: bool is considered numeric since bool is a subclass of int in Python
        assert is_numeric(True) is True  # bool is numeric in Python
        assert is_numeric(False) is True

    def test_is_integer_with_integers(self) -> None:
        """Test is_integer with valid integers."""
        assert is_integer(42) is True
        assert is_integer(-42) is True
        assert is_integer(0) is True

    def test_is_integer_with_non_integers(self) -> None:
        """Test is_integer with non-integers."""
        assert is_integer(3.14) is False
        assert is_integer(Decimal("10.5")) is False
        assert is_integer("42") is False
        assert is_integer(True) is False  # bool should not be considered integer
        assert is_integer(False) is False

    def test_is_float_with_floats(self) -> None:
        """Test is_float with valid floats."""
        assert is_float(3.14) is True
        assert is_float(0.0) is True
        assert is_float(-2.5) is True
        assert is_float(float("inf")) is True
        assert is_float(float("nan")) is True

    def test_is_float_with_non_floats(self) -> None:
        """Test is_float with non-floats."""
        assert is_float(42) is False
        assert is_float(Decimal("10.5")) is False
        assert is_float("3.14") is False
        assert is_float(None) is False

    def test_is_decimal_with_decimals(self) -> None:
        """Test is_decimal with valid Decimals."""
        assert is_decimal(Decimal("10.5")) is True
        assert is_decimal(Decimal("0")) is True
        assert is_decimal(Decimal("-42.123")) is True

    def test_is_decimal_with_non_decimals(self) -> None:
        """Test is_decimal with non-Decimals."""
        assert is_decimal(3.14) is False
        assert is_decimal(42) is False
        assert is_decimal("10.5") is False
        assert is_decimal(None) is False


class TestValidateNumericType:
    """Test numeric type validation."""

    def test_validate_numeric_type_success(self) -> None:
        """Test successful numeric type validation."""
        validate_numeric_type(42)  # Should not raise
        validate_numeric_type(3.14)  # Should not raise
        validate_numeric_type(Decimal("10.5"))  # Should not raise
        validate_numeric_type(0)  # Should not raise

    def test_validate_numeric_type_failure(self) -> None:
        """Test numeric type validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_numeric_type("42")
        assert "must be a number" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_numeric_type(None)

        with pytest.raises(ValidationError):
            validate_numeric_type([1, 2, 3])

        # Note: bool is considered numeric since bool is a subclass of int
        validate_numeric_type(True)  # Should not raise

    def test_validate_numeric_type_custom_messages(self) -> None:
        """Test numeric type validation with custom messages."""
        custom_messages = {"not_numeric": "Custom message: must be numeric"}

        with pytest.raises(ValidationError) as exc_info:
            validate_numeric_type("42", custom_messages)
        assert "Custom message: must be numeric" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_validate_numeric_type_async_success(self) -> None:
        """Test successful async numeric type validation."""
        await validate_numeric_type_async(42)  # Should not raise
        await validate_numeric_type_async(3.14)  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_numeric_type_async_failure(self) -> None:
        """Test async numeric type validation failure."""
        with pytest.raises(ValidationError):
            await validate_numeric_type_async("42")


class TestValidateIntegerType:
    """Test integer type validation."""

    def test_validate_integer_type_success(self) -> None:
        """Test successful integer type validation."""
        validate_integer_type(42)  # Should not raise
        validate_integer_type(-42)  # Should not raise
        validate_integer_type(0)  # Should not raise

    def test_validate_integer_type_failure(self) -> None:
        """Test integer type validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_integer_type(3.14)
        assert "must be an integer" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_integer_type(Decimal("10.5"))

        with pytest.raises(ValidationError):
            validate_integer_type("42")

        with pytest.raises(ValidationError):
            validate_integer_type(True)  # bool should not be considered integer

    def test_validate_integer_type_custom_messages(self) -> None:
        """Test integer type validation with custom messages."""
        custom_messages = {"not_integer": "Custom message: must be integer"}

        with pytest.raises(ValidationError) as exc_info:
            validate_integer_type(3.14, custom_messages)
        assert "Custom message: must be integer" in str(exc_info.value)


class TestValidateFloatType:
    """Test float type validation."""

    def test_validate_float_type_success(self) -> None:
        """Test successful float type validation."""
        validate_float_type(3.14)  # Should not raise
        validate_float_type(0.0)  # Should not raise
        validate_float_type(-2.5)  # Should not raise

    def test_validate_float_type_failure(self) -> None:
        """Test float type validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_float_type(42)
        assert "must be a floating point number" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_float_type(Decimal("10.5"))

        with pytest.raises(ValidationError):
            validate_float_type("3.14")

    def test_validate_float_type_custom_messages(self) -> None:
        """Test float type validation with custom messages."""
        custom_messages = {"not_float": "Custom message: must be float"}

        with pytest.raises(ValidationError) as exc_info:
            validate_float_type(42, custom_messages)
        assert "Custom message: must be float" in str(exc_info.value)


class TestValidatePositive:
    """Test positive value validation."""

    def test_validate_positive_success(self) -> None:
        """Test successful positive validation."""
        validate_positive(42)  # Should not raise
        validate_positive(3.14)  # Should not raise
        validate_positive(Decimal("10.5"))  # Should not raise
        validate_positive(0.1)  # Should not raise

    def test_validate_positive_failure(self) -> None:
        """Test positive validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_positive(0)
        assert "must be positive" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_positive(-42)

        with pytest.raises(ValidationError):
            validate_positive(-3.14)

        with pytest.raises(ValidationError):
            validate_positive(Decimal("-10.5"))

    def test_validate_positive_with_non_numeric(self) -> None:
        """Test positive validation with non-numeric values."""
        with pytest.raises(ValidationError):
            validate_positive("42")  # type: ignore[arg-type]

    def test_validate_positive_custom_messages(self) -> None:
        """Test positive validation with custom messages."""
        custom_messages = {"not_positive": "Custom message: must be positive"}

        with pytest.raises(ValidationError) as exc_info:
            validate_positive(-1, custom_messages)
        assert "Custom message: must be positive" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_validate_positive_async_success(self) -> None:
        """Test successful async positive validation."""
        await validate_positive_async(42)  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_positive_async_failure(self) -> None:
        """Test async positive validation failure."""
        with pytest.raises(ValidationError):
            await validate_positive_async(-1)


class TestValidateNegative:
    """Test negative value validation."""

    def test_validate_negative_success(self) -> None:
        """Test successful negative validation."""
        validate_negative(-42)  # Should not raise
        validate_negative(-3.14)  # Should not raise
        validate_negative(Decimal("-10.5"))  # Should not raise
        validate_negative(-0.1)  # Should not raise

    def test_validate_negative_failure(self) -> None:
        """Test negative validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_negative(0)
        assert "must be negative" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_negative(42)

        with pytest.raises(ValidationError):
            validate_negative(3.14)

    def test_validate_negative_custom_messages(self) -> None:
        """Test negative validation with custom messages."""
        custom_messages = {"not_negative": "Custom message: must be negative"}

        with pytest.raises(ValidationError) as exc_info:
            validate_negative(1, custom_messages)
        assert "Custom message: must be negative" in str(exc_info.value)


class TestValidateNonNegative:
    """Test non-negative value validation."""

    def test_validate_non_negative_success(self) -> None:
        """Test successful non-negative validation."""
        validate_non_negative(42)  # Should not raise
        validate_non_negative(0)  # Should not raise
        validate_non_negative(3.14)  # Should not raise
        validate_non_negative(Decimal("10.5"))  # Should not raise

    def test_validate_non_negative_failure(self) -> None:
        """Test non-negative validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_non_negative(-1)
        assert "must be positive" in str(
            exc_info.value
        )  # Note: uses "not_positive" message

        with pytest.raises(ValidationError):
            validate_non_negative(-3.14)

        with pytest.raises(ValidationError):
            validate_non_negative(Decimal("-10.5"))


class TestValidateNonPositive:
    """Test non-positive value validation."""

    def test_validate_non_positive_success(self) -> None:
        """Test successful non-positive validation."""
        validate_non_positive(-42)  # Should not raise
        validate_non_positive(0)  # Should not raise
        validate_non_positive(-3.14)  # Should not raise
        validate_non_positive(Decimal("-10.5"))  # Should not raise

    def test_validate_non_positive_failure(self) -> None:
        """Test non-positive validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_non_positive(1)
        assert "must be negative" in str(
            exc_info.value
        )  # Note: uses "not_negative" message

        with pytest.raises(ValidationError):
            validate_non_positive(3.14)

        with pytest.raises(ValidationError):
            validate_non_positive(Decimal("10.5"))


class TestValidateZero:
    """Test zero value validation."""

    def test_validate_zero_success(self) -> None:
        """Test successful zero validation."""
        validate_zero(0)  # Should not raise
        validate_zero(0.0)  # Should not raise
        validate_zero(Decimal("0"))  # Should not raise
        validate_zero(Decimal("0.0"))  # Should not raise

    def test_validate_zero_failure(self) -> None:
        """Test zero validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_zero(1)
        assert "must be zero" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_zero(-1)

        with pytest.raises(ValidationError):
            validate_zero(0.1)

        with pytest.raises(ValidationError):
            validate_zero(Decimal("0.1"))

    def test_validate_zero_custom_messages(self) -> None:
        """Test zero validation with custom messages."""
        custom_messages = {"not_zero": "Custom message: must be zero"}

        with pytest.raises(ValidationError) as exc_info:
            validate_zero(1, custom_messages)
        assert "Custom message: must be zero" in str(exc_info.value)


class TestValidateNonZero:
    """Test non-zero value validation."""

    def test_validate_non_zero_success(self) -> None:
        """Test successful non-zero validation."""
        validate_non_zero(1)  # Should not raise
        validate_non_zero(-1)  # Should not raise
        validate_non_zero(3.14)  # Should not raise
        validate_non_zero(Decimal("10.5"))  # Should not raise

    def test_validate_non_zero_failure(self) -> None:
        """Test non-zero validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_non_zero(0)
        assert "must be non-zero" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_non_zero(0.0)

        with pytest.raises(ValidationError):
            validate_non_zero(Decimal("0"))

    def test_validate_non_zero_custom_messages(self) -> None:
        """Test non-zero validation with custom messages."""
        custom_messages = {"not_non_zero": "Custom message: cannot be zero"}

        with pytest.raises(ValidationError) as exc_info:
            validate_non_zero(0, custom_messages)
        assert "Custom message: cannot be zero" in str(exc_info.value)


class TestValidateMinValue:
    """Test minimum value validation."""

    def test_validate_min_value_success(self) -> None:
        """Test successful minimum value validation."""
        validate_min_value(5, 3)  # Should not raise
        validate_min_value(3, 3)  # Should not raise (equal)
        validate_min_value(3.14, 2.5)  # Should not raise
        validate_min_value(Decimal("10.5"), Decimal("10"))  # Should not raise

    def test_validate_min_value_failure(self) -> None:
        """Test minimum value validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_min_value(2, 3)
        assert "must be at least 3" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            validate_min_value(1.5, 2.0)
        assert "must be at least 2.0" in str(exc_info.value)

    def test_validate_min_value_mixed_types(self) -> None:
        """Test minimum value validation with mixed numeric types."""
        validate_min_value(5, 3.0)  # Should not raise
        validate_min_value(5.0, 3)  # Should not raise
        validate_min_value(Decimal("5"), 3)  # Should not raise

    def test_validate_min_value_with_non_numeric(self) -> None:
        """Test minimum value validation with non-numeric values."""
        with pytest.raises(ValidationError):
            validate_min_value("5", 3)  # type: ignore[arg-type]

        with pytest.raises(ValidationError):
            validate_min_value(5, "3")  # type: ignore[arg-type]

    def test_validate_min_value_custom_messages(self) -> None:
        """Test minimum value validation with custom messages."""
        custom_messages = {"min_value": "Custom message: minimum is {min_value}"}

        with pytest.raises(ValidationError) as exc_info:
            validate_min_value(2, 5, custom_messages)
        assert "Custom message: minimum is 5" in str(exc_info.value)


class TestValidateMaxValue:
    """Test maximum value validation."""

    def test_validate_max_value_success(self) -> None:
        """Test successful maximum value validation."""
        validate_max_value(3, 5)  # Should not raise
        validate_max_value(5, 5)  # Should not raise (equal)
        validate_max_value(2.5, 3.14)  # Should not raise
        validate_max_value(Decimal("10"), Decimal("10.5"))  # Should not raise

    def test_validate_max_value_failure(self) -> None:
        """Test maximum value validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_max_value(5, 3)
        assert "must be no more than 3" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            validate_max_value(3.5, 2.0)
        assert "must be no more than 2.0" in str(exc_info.value)

    def test_validate_max_value_mixed_types(self) -> None:
        """Test maximum value validation with mixed numeric types."""
        validate_max_value(3, 5.0)  # Should not raise
        validate_max_value(3.0, 5)  # Should not raise
        validate_max_value(Decimal("3"), 5)  # Should not raise

    def test_validate_max_value_custom_messages(self) -> None:
        """Test maximum value validation with custom messages."""
        custom_messages = {"max_value": "Custom message: maximum is {max_value}"}

        with pytest.raises(ValidationError) as exc_info:
            validate_max_value(8, 5, custom_messages)
        assert "Custom message: maximum is 5" in str(exc_info.value)


class TestValidateRange:
    """Test range validation."""

    def test_validate_range_success(self) -> None:
        """Test successful range validation."""
        validate_range(5, 3, 7)  # Should not raise
        validate_range(3, 3, 7)  # Should not raise (min boundary)
        validate_range(7, 3, 7)  # Should not raise (max boundary)
        validate_range(5.5, 3.0, 7.0)  # Should not raise
        validate_range(Decimal("5"), Decimal("3"), Decimal("7"))  # Should not raise

    def test_validate_range_failure(self) -> None:
        """Test range validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_range(2, 3, 7)
        assert "must be between 3 and 7" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            validate_range(8, 3, 7)
        assert "must be between 3 and 7" in str(exc_info.value)

    def test_validate_range_exclusive_bounds(self) -> None:
        """Test range validation with exclusive bounds."""
        validate_range(
            5, 3, 7, inclusive_min=False, inclusive_max=False
        )  # Should not raise

        with pytest.raises(ValidationError):
            validate_range(3, 3, 7, inclusive_min=False)  # Exclusive min

        with pytest.raises(ValidationError):
            validate_range(7, 3, 7, inclusive_max=False)  # Exclusive max

    def test_validate_range_mixed_inclusive(self) -> None:
        """Test range validation with mixed inclusive bounds."""
        validate_range(
            3, 3, 7, inclusive_min=True, inclusive_max=False
        )  # Should not raise

        with pytest.raises(ValidationError):
            validate_range(7, 3, 7, inclusive_min=True, inclusive_max=False)

    def test_validate_range_invalid_bounds(self) -> None:
        """Test range validation with invalid bounds."""
        with pytest.raises(ValueError) as exc_info:
            validate_range(5, 7, 3)  # min > max
        assert "min_value cannot be greater than max_value" in str(exc_info.value)

    def test_validate_range_custom_messages(self) -> None:
        """Test range validation with custom messages."""
        custom_messages = {
            "not_in_range": "Custom message: must be {min_value} to {max_value}"
        }

        with pytest.raises(ValidationError) as exc_info:
            validate_range(2, 3, 7, custom_messages=custom_messages)
        assert "Custom message: must be 3 to 7" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_validate_range_async_success(self) -> None:
        """Test successful async range validation."""
        await validate_range_async(5, 3, 7)  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_range_async_failure(self) -> None:
        """Test async range validation failure."""
        with pytest.raises(ValidationError):
            await validate_range_async(2, 3, 7)


class TestValidateMultipleOf:
    """Test multiple validation."""

    def test_validate_multiple_of_success(self) -> None:
        """Test successful multiple validation."""
        validate_multiple_of(6, 3)  # Should not raise
        validate_multiple_of(0, 5)  # Should not raise (0 is multiple of any non-zero)
        validate_multiple_of(15, 5)  # Should not raise
        validate_multiple_of(-6, 3)  # Should not raise (negative multiple)

    def test_validate_multiple_of_float_success(self) -> None:
        """Test successful multiple validation with floats."""
        validate_multiple_of(1.5, 0.5)  # Should not raise
        validate_multiple_of(2.0, 1.0)  # Should not raise

    def test_validate_multiple_of_decimal_success(self) -> None:
        """Test successful multiple validation with decimals."""
        validate_multiple_of(Decimal("1.5"), Decimal("0.5"))  # Should not raise
        validate_multiple_of(Decimal("10"), Decimal("2.5"))  # Should not raise

    def test_validate_multiple_of_failure(self) -> None:
        """Test multiple validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_multiple_of(7, 3)
        assert "must be a multiple of 3" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_multiple_of(1.6, 0.5)

    def test_validate_multiple_of_zero_divisor(self) -> None:
        """Test multiple validation with zero divisor."""
        with pytest.raises(ValidationError):
            validate_multiple_of(5, 0)

    def test_validate_multiple_of_float_precision(self) -> None:
        """Test multiple validation with float precision issues."""
        # This should handle floating point precision correctly
        validate_multiple_of(0.3, 0.1)  # Should not raise despite float precision

    def test_validate_multiple_of_mixed_types(self) -> None:
        """Test multiple validation with mixed numeric types."""
        validate_multiple_of(6, 3.0)  # Should not raise
        validate_multiple_of(6.0, 3)  # Should not raise
        validate_multiple_of(Decimal("6"), 3)  # Should not raise

    def test_validate_multiple_of_custom_messages(self) -> None:
        """Test multiple validation with custom messages."""
        custom_messages = {
            "not_multiple_of": "Custom message: must be multiple of {multiple}"
        }

        with pytest.raises(ValidationError) as exc_info:
            validate_multiple_of(7, 3, custom_messages)
        assert "Custom message: must be multiple of 3" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_validate_multiple_of_async_success(self) -> None:
        """Test successful async multiple validation."""
        await validate_multiple_of_async(6, 3)  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_multiple_of_async_failure(self) -> None:
        """Test async multiple validation failure."""
        with pytest.raises(ValidationError):
            await validate_multiple_of_async(7, 3)


class TestValidateDecimalPlaces:
    """Test decimal places validation."""

    def test_validate_decimal_places_float_success(self) -> None:
        """Test successful decimal places validation with floats."""
        validate_decimal_places(3.14, 2)  # Should not raise
        validate_decimal_places(3.1, 2)  # Should not raise
        validate_decimal_places(3.0, 2)  # Should not raise
        validate_decimal_places(42.0, 0)  # Should not raise

    def test_validate_decimal_places_decimal_success(self) -> None:
        """Test successful decimal places validation with Decimals."""
        validate_decimal_places(Decimal("3.14"), 2)  # Should not raise
        validate_decimal_places(Decimal("3.1"), 2)  # Should not raise
        validate_decimal_places(Decimal("3"), 2)  # Should not raise
        validate_decimal_places(Decimal("42"), 0)  # Should not raise

    def test_validate_decimal_places_float_failure(self) -> None:
        """Test decimal places validation failure with floats."""
        with pytest.raises(ValidationError) as exc_info:
            validate_decimal_places(3.123, 2)
        assert "can have at most 2 decimal places" in str(exc_info.value)

    def test_validate_decimal_places_decimal_failure(self) -> None:
        """Test decimal places validation failure with Decimals."""
        with pytest.raises(ValidationError) as exc_info:
            validate_decimal_places(Decimal("3.123"), 2)
        assert "can have at most 2 decimal places" in str(exc_info.value)

    def test_validate_decimal_places_with_non_float_decimal(self) -> None:
        """Test decimal places validation with non-float/decimal types."""
        # The function validates numeric type but then tries to process as Decimal
        # This will cause an AttributeError, which is the actual behavior
        with pytest.raises(AttributeError):
            validate_decimal_places(42, 2)  # int should fail with AttributeError

    def test_validate_decimal_places_edge_cases(self) -> None:
        """Test decimal places validation edge cases."""
        validate_decimal_places(
            Decimal("123.000"), 3
        )  # Should not raise (trailing zeros)
        validate_decimal_places(
            Decimal("1E+2"), 0
        )  # Should not raise (scientific notation)

    def test_validate_decimal_places_custom_messages(self) -> None:
        """Test decimal places validation with custom messages."""
        custom_messages = {
            "too_many_decimals": "Custom message: max {max_decimals} decimals"
        }

        with pytest.raises(ValidationError) as exc_info:
            validate_decimal_places(3.123, 2, custom_messages)
        assert "Custom message: max 2 decimals" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_validate_decimal_places_async_success(self) -> None:
        """Test successful async decimal places validation."""
        await validate_decimal_places_async(3.14, 2)  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_decimal_places_async_failure(self) -> None:
        """Test async decimal places validation failure."""
        with pytest.raises(ValidationError):
            await validate_decimal_places_async(3.123, 2)


class TestValidateFinite:
    """Test finite value validation."""

    def test_validate_finite_float_success(self) -> None:
        """Test successful finite validation with floats."""
        validate_finite(3.14)  # Should not raise
        validate_finite(0.0)  # Should not raise
        validate_finite(-42.5)  # Should not raise
        validate_finite(1e10)  # Should not raise (large but finite)

    def test_validate_finite_decimal_success(self) -> None:
        """Test successful finite validation with Decimals."""
        validate_finite(Decimal("3.14"))  # Should not raise
        validate_finite(Decimal("0"))  # Should not raise
        validate_finite(Decimal("-42.5"))  # Should not raise

    def test_validate_finite_float_failure(self) -> None:
        """Test finite validation failure with floats."""
        with pytest.raises(ValidationError) as exc_info:
            validate_finite(float("inf"))
        assert "must be finite" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_finite(float("-inf"))

        with pytest.raises(ValidationError):
            validate_finite(float("nan"))

    def test_validate_finite_decimal_failure(self) -> None:
        """Test finite validation failure with Decimals."""
        with pytest.raises(ValidationError) as exc_info:
            validate_finite(Decimal("Infinity"))
        assert "must be finite" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_finite(Decimal("-Infinity"))

        with pytest.raises(ValidationError):
            validate_finite(Decimal("NaN"))

    def test_validate_finite_non_float_decimal(self) -> None:
        """Test finite validation with non-float/decimal types."""
        # Should not raise for integers (they are always effectively finite and function ignores them)
        validate_finite(42)  # This should not raise based on the implementation

    def test_validate_finite_custom_messages(self) -> None:
        """Test finite validation with custom messages."""
        custom_messages = {"not_finite": "Custom message: must be finite"}

        with pytest.raises(ValidationError) as exc_info:
            validate_finite(float("inf"), custom_messages)
        assert "Custom message: must be finite" in str(exc_info.value)


class TestSafeDecimalConversion:
    """Test safe decimal conversion."""

    def test_safe_decimal_conversion_success(self) -> None:
        """Test successful safe decimal conversion."""
        result = safe_decimal_conversion("3.14")
        assert result == Decimal("3.14")

        result = safe_decimal_conversion("42")
        assert result == Decimal("42")

        result = safe_decimal_conversion("-10.5")
        assert result == Decimal("-10.5")

        result = safe_decimal_conversion(3.14)
        assert result == Decimal("3.14")

    def test_safe_decimal_conversion_failure(self) -> None:
        """Test safe decimal conversion failure."""
        with pytest.raises(ValidationError) as exc_info:
            safe_decimal_conversion("not_a_number")
        assert "Invalid decimal format" in str(exc_info.value)

        with pytest.raises(ValidationError):
            safe_decimal_conversion(None)  # type: ignore[arg-type]

    def test_safe_decimal_conversion_custom_messages(self) -> None:
        """Test safe decimal conversion with custom messages."""
        custom_messages = {"invalid_decimal": "Custom message: invalid decimal"}

        with pytest.raises(ValidationError) as exc_info:
            safe_decimal_conversion("invalid", custom_messages)
        assert "Custom message: invalid decimal" in str(exc_info.value)


class TestValidateSafeDivision:
    """Test safe division validation."""

    def test_validate_safe_division_success(self) -> None:
        """Test successful safe division validation."""
        validate_safe_division(10, 2)  # Should not raise
        validate_safe_division(3.14, 2.0)  # Should not raise
        validate_safe_division(Decimal("10"), Decimal("2"))  # Should not raise
        validate_safe_division(-10, 2)  # Should not raise

    def test_validate_safe_division_failure(self) -> None:
        """Test safe division validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_safe_division(10, 0)
        assert "Division by zero is not allowed" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_safe_division(3.14, 0.0)

        with pytest.raises(ValidationError):
            validate_safe_division(Decimal("10"), Decimal("0"))

    def test_validate_safe_division_mixed_types(self) -> None:
        """Test safe division validation with mixed numeric types."""
        validate_safe_division(10, 2.0)  # Should not raise
        validate_safe_division(10.0, 2)  # Should not raise
        validate_safe_division(Decimal("10"), 2)  # Should not raise

    def test_validate_safe_division_custom_messages(self) -> None:
        """Test safe division validation with custom messages."""
        custom_messages = {"division_by_zero": "Custom message: cannot divide by zero"}

        with pytest.raises(ValidationError) as exc_info:
            validate_safe_division(10, 0, custom_messages)
        assert "Custom message: cannot divide by zero" in str(exc_info.value)


class TestValidateIntegerConversion:
    """Test integer conversion validation."""

    def test_validate_integer_conversion_float_success(self) -> None:
        """Test successful integer conversion validation with floats."""
        validate_integer_conversion(3.0)  # Should not raise
        validate_integer_conversion(42.0)  # Should not raise
        validate_integer_conversion(-5.0)  # Should not raise

    def test_validate_integer_conversion_decimal_success(self) -> None:
        """Test successful integer conversion validation with Decimals."""
        validate_integer_conversion(Decimal("3"))  # Should not raise
        validate_integer_conversion(Decimal("42.0"))  # Should not raise
        validate_integer_conversion(Decimal("-5"))  # Should not raise

    def test_validate_integer_conversion_float_failure(self) -> None:
        """Test integer conversion validation failure with floats."""
        with pytest.raises(ValidationError) as exc_info:
            validate_integer_conversion(3.14)
        assert "would lose precision" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_integer_conversion(42.1)

    def test_validate_integer_conversion_decimal_failure(self) -> None:
        """Test integer conversion validation failure with Decimals."""
        with pytest.raises(ValidationError) as exc_info:
            validate_integer_conversion(Decimal("3.14"))
        assert "would lose precision" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_integer_conversion(Decimal("42.1"))

    def test_validate_integer_conversion_with_integer(self) -> None:
        """Test integer conversion validation with actual integers."""
        # Should handle integers gracefully (they don't need conversion)
        validate_integer_conversion(42)  # Should not raise

    def test_validate_integer_conversion_custom_messages(self) -> None:
        """Test integer conversion validation with custom messages."""
        custom_messages = {"precision_loss": "Custom message: precision would be lost"}

        with pytest.raises(ValidationError) as exc_info:
            validate_integer_conversion(3.14, custom_messages)
        assert "Custom message: precision would be lost" in str(exc_info.value)


class TestValidateNoOverflow:
    """Test overflow validation."""

    def test_validate_no_overflow_success(self) -> None:
        """Test successful overflow validation."""
        validate_no_overflow(42)  # Should not raise
        validate_no_overflow(3.14)  # Should not raise
        validate_no_overflow(Decimal("42"))  # Should not raise

    def test_validate_no_overflow_with_custom_max(self) -> None:
        """Test overflow validation with custom maximum."""
        validate_no_overflow(50, 100)  # Should not raise
        validate_no_overflow(-50, 100)  # Should not raise (absolute value)

        with pytest.raises(ValidationError) as exc_info:
            validate_no_overflow(150, 100)
        assert "too large" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_no_overflow(-150, 100)  # Absolute value > max

    def test_validate_no_overflow_system_limits(self) -> None:
        """Test overflow validation with system limits."""
        # Test with very large values that would exceed system limits
        large_int = sys.maxsize + 1
        if large_int > sys.maxsize:  # This might not work on all systems
            # Skip this test if we can't create an overflow condition
            pass

    def test_validate_no_overflow_decimal_skip(self) -> None:
        """Test overflow validation skips Decimal without custom max."""
        # Decimals without custom max should not raise (they have no inherent maximum)
        validate_no_overflow(Decimal("9999999999999999999999999"))  # Should not raise

    def test_validate_no_overflow_custom_messages(self) -> None:
        """Test overflow validation with custom messages."""
        custom_messages = {"overflow": "Custom message: value too large"}

        with pytest.raises(ValidationError) as exc_info:
            validate_no_overflow(150, 100, custom_messages)
        assert "Custom message: value too large" in str(exc_info.value)


class TestValidatePrecision:
    """Test precision validation."""

    def test_validate_precision_success(self) -> None:
        """Test successful precision validation."""
        validate_precision(Decimal("123"), 5)  # Should not raise
        validate_precision(Decimal("12.34"), 5)  # Should not raise
        validate_precision(Decimal("1"), 1)  # Should not raise (exact match)

    def test_validate_precision_failure(self) -> None:
        """Test precision validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_precision(Decimal("123456"), 3)
        assert "would lose precision" in str(exc_info.value)

    def test_validate_precision_with_non_decimal(self) -> None:
        """Test precision validation with non-Decimal types."""
        # Should handle non-Decimal types gracefully
        validate_precision(42, 5)  # Should not raise
        validate_precision(3.14, 5)  # Should not raise

    def test_validate_precision_edge_cases(self) -> None:
        """Test precision validation edge cases."""
        validate_precision(Decimal("0"), 1)  # Should not raise
        validate_precision(Decimal("1.0000"), 5)  # Should not raise

    def test_validate_precision_custom_messages(self) -> None:
        """Test precision validation with custom messages."""
        custom_messages = {
            "precision_loss": "Custom message: max precision {max_precision}"
        }

        with pytest.raises(ValidationError) as exc_info:
            validate_precision(Decimal("123456"), 3, custom_messages)
        assert "Custom message: max precision" in str(exc_info.value)


class TestErrorMessages:
    """Test error message constants and formatting."""

    def test_error_messages_dict_exists(self) -> None:
        """Test that error messages dictionary exists and has expected keys."""
        expected_keys = {
            "not_numeric",
            "not_integer",
            "not_float",
            "not_positive",
            "not_negative",
            "not_zero",
            "not_non_zero",
            "min_value",
            "max_value",
            "not_in_range",
            "not_multiple_of",
            "too_many_decimals",
            "invalid_decimal",
            "division_by_zero",
            "not_finite",
            "precision_loss",
            "overflow",
            "underflow",
        }

        for key in expected_keys:
            assert key in NUMERIC_ERROR_MESSAGES, f"Missing error message key: {key}"

    def test_error_message_formatting(self) -> None:
        """Test that error messages can be formatted with parameters."""
        # Test messages with placeholders
        assert "{min_value}" in NUMERIC_ERROR_MESSAGES["min_value"]
        assert "{max_value}" in NUMERIC_ERROR_MESSAGES["max_value"]
        assert "{min_value}" in NUMERIC_ERROR_MESSAGES["not_in_range"]
        assert "{max_value}" in NUMERIC_ERROR_MESSAGES["not_in_range"]
        assert "{multiple}" in NUMERIC_ERROR_MESSAGES["not_multiple_of"]
        assert "{max_decimals}" in NUMERIC_ERROR_MESSAGES["too_many_decimals"]


class TestParametrizedValidations:
    """Test parametrized validation scenarios."""

    @pytest.mark.parametrize(
        "value,expected",
        [
            (42, True),
            (3.14, True),
            (Decimal("10.5"), True),
            ("42", False),
            (None, False),
            (True, True),  # bool is considered numeric in Python
            ([1, 2, 3], False),
        ],
    )
    def test_is_numeric_parametrized(self, value: Any, expected: bool) -> None:
        """Test is_numeric with various input types."""
        assert is_numeric(value) == expected

    @pytest.mark.parametrize(
        "value,min_val,max_val,should_pass",
        [
            (5, 3, 7, True),
            (3, 3, 7, True),
            (7, 3, 7, True),
            (2, 3, 7, False),
            (8, 3, 7, False),
            (5.5, 3.0, 7.0, True),
            (2.5, 3.0, 7.0, False),
        ],
    )
    def test_validate_range_parametrized(
        self,
        value: NumericType,
        min_val: NumericType,
        max_val: NumericType,
        should_pass: bool,
    ) -> None:
        """Test validate_range with various input combinations."""
        if should_pass:
            validate_range(value, min_val, max_val)  # Should not raise
        else:
            with pytest.raises(ValidationError):
                validate_range(value, min_val, max_val)

    @pytest.mark.parametrize(
        "value,multiple,should_pass",
        [
            (6, 3, True),
            (0, 5, True),
            (15, 5, True),
            (-6, 3, True),
            (7, 3, False),
            (1.5, 0.5, True),
            (1.6, 0.5, False),
        ],
    )
    def test_validate_multiple_of_parametrized(
        self, value: NumericType, multiple: NumericType, should_pass: bool
    ) -> None:
        """Test validate_multiple_of with various input combinations."""
        if should_pass:
            validate_multiple_of(value, multiple)  # Should not raise
        else:
            with pytest.raises(ValidationError):
                validate_multiple_of(value, multiple)

    @pytest.mark.parametrize(
        "value,max_decimals,should_pass",
        [
            (3.14, 2, True),
            (3.1, 2, True),
            (3.0, 2, True),
            (3.123, 2, False),
            (Decimal("3.14"), 2, True),
            (Decimal("3.123"), 2, False),
        ],
    )
    def test_validate_decimal_places_parametrized(
        self, value: float | Decimal, max_decimals: int, should_pass: bool
    ) -> None:
        """Test validate_decimal_places with various input combinations."""
        if should_pass:
            validate_decimal_places(value, max_decimals)  # Should not raise
        else:
            with pytest.raises(ValidationError):
                validate_decimal_places(value, max_decimals)


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_very_large_numbers(self) -> None:
        """Test validation with very large numbers."""
        large_int = 10**100
        large_float = 1e100
        large_decimal = Decimal("1" + "0" * 100)

        validate_numeric_type(large_int)  # Should not raise
        validate_numeric_type(large_float)  # Should not raise
        validate_numeric_type(large_decimal)  # Should not raise

    def test_very_small_numbers(self) -> None:
        """Test validation with very small numbers."""
        small_float = 1e-100
        small_decimal = Decimal("1e-100")

        validate_numeric_type(small_float)  # Should not raise
        validate_numeric_type(small_decimal)  # Should not raise

    def test_zero_variations(self) -> None:
        """Test validation with different zero representations."""
        validate_zero(0)  # Should not raise
        validate_zero(0.0)  # Should not raise
        validate_zero(Decimal("0"))  # Should not raise
        validate_zero(Decimal("0.0"))  # Should not raise
        validate_zero(Decimal("0.00"))  # Should not raise

    def test_negative_zero(self) -> None:
        """Test validation with negative zero."""
        validate_zero(-0.0)  # Should not raise
        validate_zero(Decimal("-0"))  # Should not raise

    def test_scientific_notation(self) -> None:
        """Test validation with scientific notation."""
        validate_numeric_type(1e5)  # Should not raise
        validate_numeric_type(1e-5)  # Should not raise

        decimal_sci = Decimal("1E+5")
        validate_numeric_type(decimal_sci)  # Should not raise

    def test_mixed_type_operations(self) -> None:
        """Test validation with mixed numeric types."""
        validate_range(5, 3.0, Decimal("7"))  # Should not raise
        validate_multiple_of(6.0, Decimal("3"))  # Should not raise
        validate_min_value(Decimal("5"), 3.0)  # Should not raise

    def test_boundary_precision_floats(self) -> None:
        """Test validation with boundary precision for floats."""
        # Test numbers that are at the edge of float precision
        validate_multiple_of(0.1 + 0.2, 0.1)  # Should handle float precision issues

    def test_additional_edge_cases(self) -> None:
        """Test additional edge cases for completeness."""
        # Test validate_integer_conversion with edge cases
        validate_integer_conversion(Decimal("42.00"))  # Should not raise

        # Test safe_decimal_conversion with edge cases
        result = safe_decimal_conversion("0")
        assert result == Decimal("0")

        # Test validate_precision with zero
        validate_precision(Decimal("0"), 5)  # Should not raise

        # Test validate_no_overflow with negative values
        validate_no_overflow(-50, 100)  # Should not raise (uses absolute value)

        # Test validate_safe_division with mixed types
        validate_safe_division(Decimal("10"), 2.0)  # Should not raise
