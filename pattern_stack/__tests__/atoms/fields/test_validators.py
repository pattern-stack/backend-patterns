"""Tests for field value validators."""

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from pattern_stack.atoms.fields.types import FieldType
from pattern_stack.atoms.fields.validators import (
    FieldValidationError,
    validate_field_value,
)


class TestValidateFieldValue:
    """Tests for the main validate_field_value function."""

    def test_required_field_none(self) -> None:
        """Test required field with None value."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("name", None, FieldType.TEXT, required=True)
        assert "required" in exc_info.value.message.lower()

    def test_required_field_empty_string(self) -> None:
        """Test required field with empty string."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("name", "", FieldType.TEXT, required=True)
        assert "required" in exc_info.value.message.lower()

    def test_optional_field_none(self) -> None:
        """Test optional field with None value returns None."""
        result = validate_field_value("name", None, FieldType.TEXT, required=False)
        assert result is None

    def test_optional_field_empty_string(self) -> None:
        """Test optional field with empty string returns None."""
        result = validate_field_value("name", "", FieldType.TEXT, required=False)
        assert result is None


class TestTextValidation:
    """Tests for TEXT field validation."""

    def test_valid_text(self) -> None:
        """Test valid text value."""
        result = validate_field_value("name", "Acme Corp", FieldType.TEXT)
        assert result == "Acme Corp"

    def test_text_from_number(self) -> None:
        """Test text coercion from number."""
        result = validate_field_value("code", 123, FieldType.TEXT)
        assert result == "123"

    def test_text_min_length(self) -> None:
        """Test text with min_length constraint."""
        result = validate_field_value(
            "name", "ABC", FieldType.TEXT, validation_rules={"min_length": 3}
        )
        assert result == "ABC"

    def test_text_min_length_fail(self) -> None:
        """Test text fails min_length constraint."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value(
                "name", "AB", FieldType.TEXT, validation_rules={"min_length": 3}
            )
        assert "at least 3" in exc_info.value.message

    def test_text_max_length(self) -> None:
        """Test text with max_length constraint."""
        result = validate_field_value(
            "code", "ABC", FieldType.TEXT, validation_rules={"max_length": 5}
        )
        assert result == "ABC"

    def test_text_max_length_fail(self) -> None:
        """Test text fails max_length constraint."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value(
                "code", "ABCDEF", FieldType.TEXT, validation_rules={"max_length": 5}
            )
        assert "at most 5" in exc_info.value.message

    def test_text_pattern(self) -> None:
        """Test text with pattern constraint."""
        result = validate_field_value(
            "code",
            "ABC-123",
            FieldType.TEXT,
            validation_rules={"pattern": r"^[A-Z]+-\d+$"},
        )
        assert result == "ABC-123"

    def test_text_pattern_fail(self) -> None:
        """Test text fails pattern constraint."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value(
                "code",
                "abc-123",
                FieldType.TEXT,
                validation_rules={"pattern": r"^[A-Z]+-\d+$"},
            )
        assert "pattern" in exc_info.value.message.lower()


class TestNumberValidation:
    """Tests for NUMBER field validation."""

    def test_valid_integer(self) -> None:
        """Test valid integer value."""
        result = validate_field_value("age", 25, FieldType.NUMBER)
        assert result == 25
        assert isinstance(result, int)

    def test_valid_float(self) -> None:
        """Test valid float value."""
        result = validate_field_value("score", 3.14, FieldType.NUMBER)
        assert result == 3.14
        assert isinstance(result, float)

    def test_number_from_string(self) -> None:
        """Test number coercion from string."""
        result = validate_field_value("age", "25", FieldType.NUMBER)
        assert result == 25

    def test_number_from_float_string(self) -> None:
        """Test float coercion from string."""
        result = validate_field_value("score", "3.14", FieldType.NUMBER)
        assert result == 3.14

    def test_number_invalid(self) -> None:
        """Test invalid number value."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("age", "not a number", FieldType.NUMBER)
        assert "number" in exc_info.value.message.lower()

    def test_number_boolean_rejected(self) -> None:
        """Test boolean is rejected as number."""
        with pytest.raises(FieldValidationError):
            validate_field_value("count", True, FieldType.NUMBER)

    def test_number_min(self) -> None:
        """Test number with min constraint."""
        result = validate_field_value(
            "age", 18, FieldType.NUMBER, validation_rules={"min": 0}
        )
        assert result == 18

    def test_number_min_fail(self) -> None:
        """Test number fails min constraint."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value(
                "age", -1, FieldType.NUMBER, validation_rules={"min": 0}
            )
        assert "at least 0" in exc_info.value.message

    def test_number_max(self) -> None:
        """Test number with max constraint."""
        result = validate_field_value(
            "score", 95, FieldType.NUMBER, validation_rules={"max": 100}
        )
        assert result == 95

    def test_number_max_fail(self) -> None:
        """Test number fails max constraint."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value(
                "score", 150, FieldType.NUMBER, validation_rules={"max": 100}
            )
        assert "at most 100" in exc_info.value.message


class TestBooleanValidation:
    """Tests for BOOLEAN field validation."""

    def test_valid_true(self) -> None:
        """Test valid True value."""
        result = validate_field_value("active", True, FieldType.BOOLEAN)
        assert result is True

    def test_valid_false(self) -> None:
        """Test valid False value."""
        result = validate_field_value("active", False, FieldType.BOOLEAN)
        assert result is False

    def test_boolean_from_string_true(self) -> None:
        """Test boolean coercion from 'true' string."""
        assert validate_field_value("active", "true", FieldType.BOOLEAN) is True
        assert validate_field_value("active", "True", FieldType.BOOLEAN) is True
        assert validate_field_value("active", "1", FieldType.BOOLEAN) is True
        assert validate_field_value("active", "yes", FieldType.BOOLEAN) is True

    def test_boolean_from_string_false(self) -> None:
        """Test boolean coercion from 'false' string."""
        assert validate_field_value("active", "false", FieldType.BOOLEAN) is False
        assert validate_field_value("active", "False", FieldType.BOOLEAN) is False
        assert validate_field_value("active", "0", FieldType.BOOLEAN) is False
        assert validate_field_value("active", "no", FieldType.BOOLEAN) is False

    def test_boolean_invalid(self) -> None:
        """Test invalid boolean value."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("active", "maybe", FieldType.BOOLEAN)
        assert "boolean" in exc_info.value.message.lower()


class TestDateValidation:
    """Tests for DATE field validation."""

    def test_valid_date_object(self) -> None:
        """Test valid date object."""
        d = date(2024, 1, 15)
        result = validate_field_value("start_date", d, FieldType.DATE)
        assert result == "2024-01-15"

    def test_valid_date_string(self) -> None:
        """Test valid ISO date string."""
        result = validate_field_value("start_date", "2024-01-15", FieldType.DATE)
        assert result == "2024-01-15"

    def test_invalid_date_string(self) -> None:
        """Test invalid date string."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("start_date", "01/15/2024", FieldType.DATE)
        assert "valid date" in exc_info.value.message.lower()

    def test_datetime_rejected_as_date(self) -> None:
        """Test datetime object is rejected as date (should use DATE)."""
        # Actually datetime is a subclass of date, but we want pure dates
        dt = datetime(2024, 1, 15, 10, 30, tzinfo=UTC)
        # This will fail because datetime is instance of datetime, not just date
        with pytest.raises(FieldValidationError):
            validate_field_value("start_date", dt, FieldType.DATE)


class TestDatetimeValidation:
    """Tests for DATETIME field validation."""

    def test_valid_datetime_object(self) -> None:
        """Test valid datetime object."""
        dt = datetime(2024, 1, 15, 10, 30, 0, tzinfo=UTC)
        result = validate_field_value("created_at", dt, FieldType.DATETIME)
        assert "2024-01-15" in result
        assert "10:30" in result

    def test_valid_datetime_string(self) -> None:
        """Test valid ISO datetime string."""
        result = validate_field_value(
            "created_at", "2024-01-15T10:30:00", FieldType.DATETIME
        )
        assert result == "2024-01-15T10:30:00"

    def test_valid_datetime_with_z(self) -> None:
        """Test datetime string with Z suffix."""
        result = validate_field_value(
            "created_at", "2024-01-15T10:30:00Z", FieldType.DATETIME
        )
        assert result == "2024-01-15T10:30:00Z"

    def test_invalid_datetime(self) -> None:
        """Test invalid datetime string."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("created_at", "not a datetime", FieldType.DATETIME)
        assert "valid datetime" in exc_info.value.message.lower()


class TestEmailValidation:
    """Tests for EMAIL field validation."""

    def test_valid_email(self) -> None:
        """Test valid email address."""
        result = validate_field_value("email", "user@example.com", FieldType.EMAIL)
        assert result == "user@example.com"

    def test_email_normalized_lowercase(self) -> None:
        """Test email is normalized to lowercase."""
        result = validate_field_value("email", "User@Example.COM", FieldType.EMAIL)
        assert result == "user@example.com"

    def test_email_with_plus(self) -> None:
        """Test email with plus addressing."""
        result = validate_field_value("email", "user+tag@example.com", FieldType.EMAIL)
        assert result == "user+tag@example.com"

    def test_invalid_email_no_at(self) -> None:
        """Test invalid email without @."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("email", "userexample.com", FieldType.EMAIL)
        assert "valid email" in exc_info.value.message.lower()

    def test_invalid_email_no_domain(self) -> None:
        """Test invalid email without domain."""
        with pytest.raises(FieldValidationError):
            validate_field_value("email", "user@", FieldType.EMAIL)


class TestUrlValidation:
    """Tests for URL field validation."""

    def test_valid_url(self) -> None:
        """Test valid URL."""
        result = validate_field_value("website", "https://example.com", FieldType.URL)
        assert result == "https://example.com"

    def test_valid_url_with_path(self) -> None:
        """Test valid URL with path."""
        result = validate_field_value(
            "website", "https://example.com/path/to/page", FieldType.URL
        )
        assert result == "https://example.com/path/to/page"

    def test_url_missing_scheme(self) -> None:
        """Test URL without scheme fails."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("website", "example.com", FieldType.URL)
        assert "valid URL" in exc_info.value.message


class TestCurrencyValidation:
    """Tests for CURRENCY field validation."""

    def test_valid_currency(self) -> None:
        """Test valid currency value."""
        result = validate_field_value("price", 99.99, FieldType.CURRENCY)
        assert result == "99.99"

    def test_currency_from_string(self) -> None:
        """Test currency coercion from string."""
        result = validate_field_value("price", "99.99", FieldType.CURRENCY)
        assert result == "99.99"

    def test_currency_rounded(self) -> None:
        """Test currency is rounded to 2 decimals."""
        result = validate_field_value("price", 99.999, FieldType.CURRENCY)
        assert result == "100.00"

    def test_currency_integer(self) -> None:
        """Test currency from integer."""
        result = validate_field_value("price", 100, FieldType.CURRENCY)
        assert result == "100.00"

    def test_invalid_currency(self) -> None:
        """Test invalid currency value."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("price", "not a number", FieldType.CURRENCY)
        assert "currency" in exc_info.value.message.lower()


class TestPercentageValidation:
    """Tests for PERCENTAGE field validation."""

    def test_valid_percentage(self) -> None:
        """Test valid percentage value."""
        result = validate_field_value("discount", 25.5, FieldType.PERCENTAGE)
        assert result == 25.5

    def test_percentage_zero(self) -> None:
        """Test 0% is valid."""
        result = validate_field_value("discount", 0, FieldType.PERCENTAGE)
        assert result == 0.0

    def test_percentage_hundred(self) -> None:
        """Test 100% is valid."""
        result = validate_field_value("discount", 100, FieldType.PERCENTAGE)
        assert result == 100.0

    def test_percentage_negative(self) -> None:
        """Test negative percentage fails."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("discount", -10, FieldType.PERCENTAGE)
        assert "between 0 and 100" in exc_info.value.message

    def test_percentage_over_hundred(self) -> None:
        """Test percentage over 100 fails."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("discount", 150, FieldType.PERCENTAGE)
        assert "between 0 and 100" in exc_info.value.message


class TestSelectValidation:
    """Tests for SELECT field validation."""

    def test_valid_select(self) -> None:
        """Test valid select value."""
        result = validate_field_value(
            "region", "West", FieldType.SELECT, choices=["West", "East", "Central"]
        )
        assert result == "West"

    def test_select_no_choices(self) -> None:
        """Test select without choices (any value allowed)."""
        result = validate_field_value("region", "West", FieldType.SELECT)
        assert result == "West"

    def test_select_invalid_choice(self) -> None:
        """Test select with invalid choice."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value(
                "region", "North", FieldType.SELECT, choices=["West", "East", "Central"]
            )
        assert "Must be one of" in exc_info.value.message
        assert "West" in exc_info.value.message


class TestMultiselectValidation:
    """Tests for MULTISELECT field validation."""

    def test_valid_multiselect_list(self) -> None:
        """Test valid multiselect with list."""
        result = validate_field_value(
            "tags", ["A", "B"], FieldType.MULTISELECT, choices=["A", "B", "C"]
        )
        assert result == ["A", "B"]

    def test_valid_multiselect_string(self) -> None:
        """Test valid multiselect with comma-separated string."""
        result = validate_field_value(
            "tags", "A, B", FieldType.MULTISELECT, choices=["A", "B", "C"]
        )
        assert result == ["A", "B"]

    def test_multiselect_invalid_choice(self) -> None:
        """Test multiselect with invalid choice."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value(
                "tags", ["A", "D"], FieldType.MULTISELECT, choices=["A", "B", "C"]
            )
        assert "Invalid choices" in exc_info.value.message
        assert "D" in exc_info.value.message

    def test_multiselect_invalid_type(self) -> None:
        """Test multiselect with invalid type."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("tags", 123, FieldType.MULTISELECT)
        assert "list" in exc_info.value.message.lower()


class TestReferenceValidation:
    """Tests for REFERENCE field validation."""

    def test_valid_reference(self) -> None:
        """Test valid UUID reference."""
        uuid = str(uuid4())
        result = validate_field_value("account_id", uuid, FieldType.REFERENCE)
        assert result == uuid

    def test_valid_reference_uuid_object(self) -> None:
        """Test valid UUID object reference."""
        uuid = uuid4()
        result = validate_field_value("account_id", uuid, FieldType.REFERENCE)
        assert result == str(uuid)

    def test_invalid_reference(self) -> None:
        """Test invalid UUID reference."""
        with pytest.raises(FieldValidationError) as exc_info:
            validate_field_value("account_id", "not-a-uuid", FieldType.REFERENCE)
        assert "valid UUID" in exc_info.value.message


class TestFieldValidationError:
    """Tests for FieldValidationError exception."""

    def test_error_attributes(self) -> None:
        """Test error has correct attributes."""
        error = FieldValidationError("email", "Invalid format", "bad@")
        assert error.field_name == "email"
        assert error.message == "Invalid format"
        assert error.value == "bad@"

    def test_error_string(self) -> None:
        """Test error string representation."""
        error = FieldValidationError("email", "Invalid format")
        assert str(error) == "email: Invalid format"
