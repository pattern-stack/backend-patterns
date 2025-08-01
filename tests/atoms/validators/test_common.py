"""Tests for common validation functions."""

from datetime import UTC, datetime, timedelta

import pytest

from pattern_stack.atoms.validators.common import (
    validate_date_range,
    validate_email,
    validate_future_date,
    validate_in_range,
    validate_list_length,
    validate_non_empty_list,
    validate_non_empty_string,
    validate_non_negative,
    validate_past_date,
    validate_percentage,
    validate_positive,
    validate_slug,
    validate_string_length,
    validate_unique_items,
)


class TestStringValidators:
    """Test string validation functions."""

    def test_validate_non_empty_string_success(self):
        """Test validate_non_empty_string with valid strings."""
        assert validate_non_empty_string("hello") == "hello"
        assert validate_non_empty_string("  hello  ") == "hello"
        assert validate_non_empty_string("a") == "a"

    def test_validate_non_empty_string_failure(self):
        """Test validate_non_empty_string with invalid strings."""
        with pytest.raises(ValueError, match="Cannot be empty"):
            validate_non_empty_string("")

        with pytest.raises(ValueError, match="Cannot be empty"):
            validate_non_empty_string("   ")

        with pytest.raises(ValueError, match="Cannot be empty"):
            validate_non_empty_string("\t\n")

    def test_validate_string_length_success(self):
        """Test validate_string_length with valid lengths."""
        assert validate_string_length("hello") == "hello"
        assert validate_string_length("a", min_len=1, max_len=10) == "a"
        assert (
            validate_string_length("1234567890", min_len=5, max_len=10) == "1234567890"
        )

    def test_validate_string_length_failure(self):
        """Test validate_string_length with invalid lengths."""
        with pytest.raises(ValueError, match="Length must be between 5 and 10"):
            validate_string_length("abc", min_len=5, max_len=10)

        with pytest.raises(ValueError, match="Length must be between 1 and 5"):
            validate_string_length("123456", min_len=1, max_len=5)

    def test_validate_slug_success(self):
        """Test validate_slug with valid slugs."""
        assert validate_slug("hello") == "hello"
        assert validate_slug("hello-world") == "hello-world"
        assert validate_slug("test123") == "test123"
        assert validate_slug("a-1-b-2") == "a-1-b-2"

    def test_validate_slug_failure(self):
        """Test validate_slug with invalid slugs."""
        with pytest.raises(
            ValueError,
            match="Must contain only lowercase letters, numbers, and hyphens",
        ):
            validate_slug("Hello")  # uppercase

        with pytest.raises(
            ValueError,
            match="Must contain only lowercase letters, numbers, and hyphens",
        ):
            validate_slug("hello_world")  # underscore

        with pytest.raises(
            ValueError,
            match="Must contain only lowercase letters, numbers, and hyphens",
        ):
            validate_slug("hello world")  # space

        with pytest.raises(
            ValueError,
            match="Must contain only lowercase letters, numbers, and hyphens",
        ):
            validate_slug("hello@world")  # special character

    def test_validate_email_success(self):
        """Test validate_email with valid emails."""
        assert validate_email("test@example.com") == "test@example.com"
        assert validate_email("TEST@EXAMPLE.COM") == "test@example.com"
        assert validate_email("user.name@domain.co.uk") == "user.name@domain.co.uk"

    def test_validate_email_failure(self):
        """Test validate_email with invalid emails."""
        with pytest.raises(ValueError, match="Invalid email format"):
            validate_email("invalid")

        with pytest.raises(ValueError, match="Invalid email format"):
            validate_email("@example.com")

        with pytest.raises(ValueError, match="Invalid email format"):
            validate_email("test@")

        with pytest.raises(ValueError, match="Invalid email format"):
            validate_email("test@.com")


class TestNumericValidators:
    """Test numeric validation functions."""

    def test_validate_positive_success(self):
        """Test validate_positive with valid values."""
        assert validate_positive(1) == 1
        assert validate_positive(1.5) == 1.5
        assert validate_positive(0.001) == 0.001

    def test_validate_positive_failure(self):
        """Test validate_positive with invalid values."""
        with pytest.raises(ValueError, match="Must be positive"):
            validate_positive(0)

        with pytest.raises(ValueError, match="Must be positive"):
            validate_positive(-1)

        with pytest.raises(ValueError, match="Must be positive"):
            validate_positive(-0.1)

    def test_validate_non_negative_success(self):
        """Test validate_non_negative with valid values."""
        assert validate_non_negative(0) == 0
        assert validate_non_negative(1) == 1
        assert validate_non_negative(1.5) == 1.5

    def test_validate_non_negative_failure(self):
        """Test validate_non_negative with invalid values."""
        with pytest.raises(ValueError, match="Cannot be negative"):
            validate_non_negative(-1)

        with pytest.raises(ValueError, match="Cannot be negative"):
            validate_non_negative(-0.1)

    def test_validate_percentage_success(self):
        """Test validate_percentage with valid values."""
        assert validate_percentage(0.0) == 0.0
        assert validate_percentage(0.5) == 0.5
        assert validate_percentage(1.0) == 1.0

    def test_validate_percentage_failure(self):
        """Test validate_percentage with invalid values."""
        with pytest.raises(ValueError, match="Must be between 0 and 1"):
            validate_percentage(-0.1)

        with pytest.raises(ValueError, match="Must be between 0 and 1"):
            validate_percentage(1.1)

    def test_validate_in_range_success(self):
        """Test validate_in_range with valid values."""
        assert validate_in_range(5.0, 1.0, 10.0) == 5.0
        assert validate_in_range(1.0, 1.0, 10.0) == 1.0
        assert validate_in_range(10.0, 1.0, 10.0) == 10.0

    def test_validate_in_range_failure(self):
        """Test validate_in_range with invalid values."""
        with pytest.raises(ValueError, match="Must be between 1.0 and 10.0"):
            validate_in_range(0.5, 1.0, 10.0)

        with pytest.raises(ValueError, match="Must be between 1.0 and 10.0"):
            validate_in_range(10.5, 1.0, 10.0)


class TestCollectionValidators:
    """Test collection validation functions."""

    def test_validate_non_empty_list_success(self):
        """Test validate_non_empty_list with valid lists."""
        assert validate_non_empty_list([1]) == [1]
        assert validate_non_empty_list([1, 2, 3]) == [1, 2, 3]
        assert validate_non_empty_list(["a", "b"]) == ["a", "b"]

    def test_validate_non_empty_list_failure(self):
        """Test validate_non_empty_list with invalid lists."""
        with pytest.raises(ValueError, match="List cannot be empty"):
            validate_non_empty_list([])

    def test_validate_unique_items_success(self):
        """Test validate_unique_items with valid lists."""
        assert validate_unique_items([1, 2, 3]) == [1, 2, 3]
        assert validate_unique_items(["a", "b", "c"]) == ["a", "b", "c"]
        assert validate_unique_items([1]) == [1]

    def test_validate_unique_items_failure(self):
        """Test validate_unique_items with invalid lists."""
        with pytest.raises(ValueError, match="List must contain unique items"):
            validate_unique_items([1, 2, 2])

        with pytest.raises(ValueError, match="List must contain unique items"):
            validate_unique_items(["a", "b", "a"])

    def test_validate_list_length_success(self):
        """Test validate_list_length with valid lengths."""
        assert validate_list_length([1, 2, 3], min_len=2, max_len=5) == [1, 2, 3]
        assert validate_list_length([1], min_len=1, max_len=1) == [1]
        assert validate_list_length([1, 2], min_len=0) == [1, 2]  # No max limit

    def test_validate_list_length_failure(self):
        """Test validate_list_length with invalid lengths."""
        with pytest.raises(ValueError, match="List must have at least 2 items"):
            validate_list_length([1], min_len=2, max_len=5)

        with pytest.raises(ValueError, match="List cannot have more than 2 items"):
            validate_list_length([1, 2, 3], min_len=0, max_len=2)


class TestDateTimeValidators:
    """Test date/time validation functions."""

    def test_validate_future_date_success(self):
        """Test validate_future_date with valid dates."""
        future_date = datetime.now(UTC) + timedelta(days=1)
        assert validate_future_date(future_date) == future_date

    def test_validate_future_date_failure(self):
        """Test validate_future_date with invalid dates."""
        past_date = datetime.now(UTC) - timedelta(days=1)
        with pytest.raises(ValueError, match="Date must be in the future"):
            validate_future_date(past_date)

        # Current time might be considered past due to execution time
        current_date = datetime.now(UTC)
        with pytest.raises(ValueError, match="Date must be in the future"):
            validate_future_date(current_date)

    def test_validate_past_date_success(self):
        """Test validate_past_date with valid dates."""
        past_date = datetime.now(UTC) - timedelta(days=1)
        assert validate_past_date(past_date) == past_date

    def test_validate_past_date_failure(self):
        """Test validate_past_date with invalid dates."""
        future_date = datetime.now(UTC) + timedelta(days=1)
        with pytest.raises(ValueError, match="Date must be in the past"):
            validate_past_date(future_date)

    def test_validate_date_range_success(self):
        """Test validate_date_range with valid ranges."""
        start = datetime.now(UTC) - timedelta(days=2)
        end = datetime.now(UTC) - timedelta(days=1)
        assert validate_date_range(start, end) == (start, end)

    def test_validate_date_range_failure(self):
        """Test validate_date_range with invalid ranges."""
        start = datetime.now(UTC) - timedelta(days=1)
        end = datetime.now(UTC) - timedelta(days=2)

        with pytest.raises(ValueError, match="Start date must be before end date"):
            validate_date_range(start, end)

        # Same dates should also fail
        same_date = datetime.now(UTC)
        with pytest.raises(ValueError, match="Start date must be before end date"):
            validate_date_range(same_date, same_date)


class TestEdgeCases:
    """Test edge cases and type safety."""

    def test_string_validators_with_unicode(self):
        """Test string validators with unicode characters."""
        assert validate_non_empty_string("café") == "café"
        assert validate_string_length("café", min_len=1, max_len=10) == "café"

        # Slug should not accept unicode
        with pytest.raises(ValueError):
            validate_slug("café")

    def test_numeric_validators_with_edge_values(self):
        """Test numeric validators with edge values."""
        # Test with very small positive numbers
        assert validate_positive(1e-10) == 1e-10

        # Test percentage boundaries
        assert validate_percentage(0.0) == 0.0
        assert validate_percentage(1.0) == 1.0

    def test_list_validators_with_different_types(self):
        """Test list validators with different data types."""
        # Mixed types
        mixed_list = [1, "a", 2.5]
        assert validate_non_empty_list(mixed_list) == mixed_list
        assert validate_list_length(mixed_list, min_len=1, max_len=5) == mixed_list

        # String list uniqueness
        assert validate_unique_items(["a", "b", "c"]) == ["a", "b", "c"]

        with pytest.raises(ValueError):
            validate_unique_items(["a", "b", "a"])

    def test_datetime_edge_cases(self):
        """Test datetime validators with edge cases."""
        # Test with larger time deltas to avoid timing issues
        now = datetime.now(UTC)
        future_time = now + timedelta(seconds=1)  # Use seconds instead of microseconds
        past_time = now - timedelta(seconds=1)

        assert validate_future_date(future_time) == future_time
        assert validate_past_date(past_time) == past_time

        # Test with timezone-aware datetimes
        now_aware = datetime.now(UTC)
        future_aware = now_aware + timedelta(days=1)
        past_aware = now_aware - timedelta(days=1)

        assert validate_future_date(future_aware) == future_aware
        assert validate_past_date(past_aware) == past_aware
