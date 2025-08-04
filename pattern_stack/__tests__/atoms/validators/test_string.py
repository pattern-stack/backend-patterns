"""Tests for string validation utilities."""

import re

import pytest

from pattern_stack.atoms.validators.string import (
    ValidationError,
    is_string,
    sanitize_unicode,
    validate_alpha_only,
    validate_alphanumeric_only,
    validate_case,
    validate_contains_none,
    validate_credit_card,
    validate_credit_card_async,
    validate_email,
    validate_email_async,
    validate_length,
    validate_no_leading_trailing_whitespace,
    validate_numeric_only,
    validate_pattern,
    validate_phone,
    validate_phone_async,
    validate_required,
    validate_required_async,
    validate_string_type,
    validate_url,
    validate_url_async,
    validate_uuid,
    validate_uuid_async,
)


class TestStringTypeChecks:
    """Test string type checking functions."""

    def test_is_string_with_string(self) -> None:
        """Test is_string with valid string."""
        assert is_string("hello") is True
        assert is_string("") is True
        assert is_string("123") is True

    def test_is_string_with_non_string(self) -> None:
        """Test is_string with non-string types."""
        assert is_string(123) is False
        assert is_string(None) is False
        assert is_string([]) is False
        assert is_string({}) is False
        assert is_string(12.5) is False


class TestValidateStringType:
    """Test string type validation."""

    def test_validate_string_type_success(self) -> None:
        """Test successful string type validation."""
        validate_string_type("hello")  # Should not raise
        validate_string_type("")  # Should not raise

    def test_validate_string_type_failure(self) -> None:
        """Test string type validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_string_type(123)
        assert "must be a string" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_string_type(None)

        with pytest.raises(ValidationError):
            validate_string_type([])


class TestValidateRequired:
    """Test required field validation."""

    def test_validate_required_success(self) -> None:
        """Test successful required validation."""
        validate_required("hello")  # Should not raise
        validate_required("   text   ")  # Should not raise
        validate_required(123)  # Should not raise

    def test_validate_required_failure(self) -> None:
        """Test required validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_required(None)
        assert "required" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_required("")

        with pytest.raises(ValidationError):
            validate_required("   ")  # Only whitespace


class TestValidateLength:
    """Test string length validation."""

    def test_validate_length_min_success(self) -> None:
        """Test minimum length validation success."""
        validate_length("hello", min_length=3)
        validate_length("hello", min_length=5)

    def test_validate_length_min_failure(self) -> None:
        """Test minimum length validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_length("hi", min_length=5)
        assert "at least 5 characters" in str(exc_info.value)

    def test_validate_length_max_success(self) -> None:
        """Test maximum length validation success."""
        validate_length("hi", max_length=5)
        validate_length("hello", max_length=5)

    def test_validate_length_max_failure(self) -> None:
        """Test maximum length validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_length("toolong", max_length=5)
        assert "no more than 5 characters" in str(exc_info.value)

    def test_validate_length_exact_success(self) -> None:
        """Test exact length validation success."""
        validate_length("hello", exact_length=5)

    def test_validate_length_exact_failure(self) -> None:
        """Test exact length validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_length("hi", exact_length=5)
        assert "exactly 5 characters" in str(exc_info.value)

    def test_validate_length_range_success(self) -> None:
        """Test length range validation success."""
        validate_length("hello", min_length=3, max_length=10)

    def test_validate_length_non_string(self) -> None:
        """Test length validation with non-string."""
        with pytest.raises(ValidationError):
            validate_length(123, min_length=1)  # type: ignore[arg-type]


class TestValidatePattern:
    """Test pattern validation."""

    def test_validate_pattern_success(self) -> None:
        """Test successful pattern validation."""
        validate_pattern("hello123", r"^[a-z]+\d+$")
        validate_pattern("ABC", r"^[A-Z]+$")

    def test_validate_pattern_failure(self) -> None:
        """Test pattern validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_pattern("hello", r"^\d+$")
        assert "does not match required pattern" in str(exc_info.value)

    def test_validate_pattern_compiled_regex(self) -> None:
        """Test pattern validation with compiled regex."""
        pattern = re.compile(r"^\d+$")
        validate_pattern("123", pattern)

        with pytest.raises(ValidationError):
            validate_pattern("abc", pattern)


class TestValidateEmail:
    """Test email validation."""

    def test_validate_email_success(self) -> None:
        """Test successful email validation."""
        valid_emails = [
            "user@example.com",
            "test.email+tag@domain.co.uk",
            "user123@test-domain.org",
            "simple@domain.net",
        ]

        for email in valid_emails:
            validate_email(email)  # Should not raise

    def test_validate_email_failure(self) -> None:
        """Test email validation failure."""
        invalid_emails = [
            "not-an-email",
            "@domain.com",
            "user@",
            "user..name@domain.com",
            "user@domain",
            "",
        ]

        for email in invalid_emails:
            with pytest.raises(ValidationError) as exc_info:
                validate_email(email)
            assert "Invalid email" in str(exc_info.value)


class TestValidateUrl:
    """Test URL validation."""

    def test_validate_url_success(self) -> None:
        """Test successful URL validation."""
        valid_urls = [
            "https://example.com",
            "http://test.org/path",
            "https://sub.domain.co.uk/path?query=value",
            "http://localhost:8080",
        ]

        for url in valid_urls:
            validate_url(url)  # Should not raise

    def test_validate_url_failure(self) -> None:
        """Test URL validation failure."""
        invalid_urls = [
            "not-a-url",
            "ftp://example.com",  # Not in default schemes
            "https://",
            "http://.com",
            "",
        ]

        for url in invalid_urls:
            with pytest.raises(ValidationError) as exc_info:
                validate_url(url)
            assert "Invalid URL" in str(exc_info.value)

    def test_validate_url_custom_schemes(self) -> None:
        """Test URL validation with custom schemes."""
        validate_url("ftp://example.com", schemes=["ftp", "http", "https"])

        with pytest.raises(ValidationError):
            validate_url("ftp://example.com", schemes=["http", "https"])


class TestValidatePhone:
    """Test phone number validation."""

    def test_validate_phone_international_success(self) -> None:
        """Test successful international phone validation."""
        valid_phones = [
            "+1234567890",
            "+12345678901234",
            "+441234567890",
        ]

        for phone in valid_phones:
            validate_phone(phone)  # Should not raise

    def test_validate_phone_us_success(self) -> None:
        """Test successful US phone validation."""
        valid_us_phones = [
            "2345678901",
            "+12345678901",
            "15551234567",
        ]

        for phone in valid_us_phones:
            validate_phone(phone, country_code="US")  # Should not raise

    def test_validate_phone_failure(self) -> None:
        """Test phone validation failure."""
        invalid_phones = [
            "123",  # Too short
            "+1",  # Too short
            "not-a-phone",
            "",
        ]

        for phone in invalid_phones:
            with pytest.raises(ValidationError) as exc_info:
                validate_phone(phone)
            assert "Invalid phone" in str(exc_info.value)


class TestValidateUuid:
    """Test UUID validation."""

    def test_validate_uuid_success(self) -> None:
        """Test successful UUID validation."""
        valid_uuids = [
            "550e8400-e29b-41d4-a716-446655440000",
            "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
            "123e4567-e89b-12d3-a456-426614174000",
        ]

        for uuid in valid_uuids:
            validate_uuid(uuid)  # Should not raise

    def test_validate_uuid_failure(self) -> None:
        """Test UUID validation failure."""
        invalid_uuids = [
            "not-a-uuid",
            "550e8400-e29b-41d4-a716",  # Too short
            "550e8400-e29b-41d4-a716-446655440000-extra",  # Too long
            "",
        ]

        for uuid in invalid_uuids:
            with pytest.raises(ValidationError) as exc_info:
                validate_uuid(uuid)
            assert "Invalid UUID" in str(exc_info.value)

    def test_validate_uuid_version(self) -> None:
        """Test UUID version validation."""
        uuid_v4 = "550e8400-e29b-41d4-a716-446655440000"
        validate_uuid(uuid_v4, version=4)  # Should not raise

        with pytest.raises(ValidationError):
            validate_uuid(uuid_v4, version=1)


class TestValidateCreditCard:
    """Test credit card validation."""

    def test_validate_credit_card_success(self) -> None:
        """Test successful credit card validation."""
        # These are test credit card numbers that pass Luhn check
        valid_cards = [
            "4532015112830366",  # Visa
            "5425233430109903",  # MasterCard
            "378282246310005",  # American Express (valid test number)
        ]

        for card in valid_cards:
            validate_credit_card(card)  # Should not raise

    def test_validate_credit_card_with_spaces(self) -> None:
        """Test credit card validation with spaces."""
        validate_credit_card("4532 0151 1283 0366")  # Should not raise

    def test_validate_credit_card_failure(self) -> None:
        """Test credit card validation failure."""
        invalid_cards = [
            "1234567890123456",  # Fails Luhn check
            "123",  # Too short
            "12345678901234567890",  # Too long
            "not-a-card",
            "",
        ]

        for card in invalid_cards:
            with pytest.raises(ValidationError):
                validate_credit_card(card)


class TestValidateContainsNone:
    """Test forbidden content validation."""

    def test_validate_contains_none_success(self) -> None:
        """Test successful forbidden content validation."""
        validate_contains_none("hello world", ["spam", "bad"])

    def test_validate_contains_none_failure(self) -> None:
        """Test forbidden content validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_contains_none("hello spam world", ["spam", "bad"])
        assert "forbidden" in str(exc_info.value)

    def test_validate_contains_none_case_sensitive(self) -> None:
        """Test case sensitivity in forbidden content validation."""
        validate_contains_none("hello SPAM world", ["spam"], case_sensitive=True)

        with pytest.raises(ValidationError):
            validate_contains_none("hello SPAM world", ["spam"], case_sensitive=False)


class TestValidateAlphaOnly:
    """Test alphabetic-only validation."""

    def test_validate_alpha_only_success(self) -> None:
        """Test successful alphabetic validation."""
        validate_alpha_only("hello")
        validate_alpha_only("ABC")

    def test_validate_alpha_only_failure(self) -> None:
        """Test alphabetic validation failure."""
        invalid_strings = ["hello123", "hello!", "hello world", "123", ""]

        for string in invalid_strings:
            with pytest.raises(ValidationError) as exc_info:
                validate_alpha_only(string)
            assert "alphabetic" in str(exc_info.value)


class TestValidateAlphanumericOnly:
    """Test alphanumeric-only validation."""

    def test_validate_alphanumeric_only_success(self) -> None:
        """Test successful alphanumeric validation."""
        validate_alphanumeric_only("hello123")
        validate_alphanumeric_only("ABC")
        validate_alphanumeric_only("123")

    def test_validate_alphanumeric_only_failure(self) -> None:
        """Test alphanumeric validation failure."""
        invalid_strings = ["hello!", "hello world", "test@example", ""]

        for string in invalid_strings:
            with pytest.raises(ValidationError) as exc_info:
                validate_alphanumeric_only(string)
            assert "alphanumeric" in str(exc_info.value)


class TestValidateNumericOnly:
    """Test numeric-only validation."""

    def test_validate_numeric_only_success(self) -> None:
        """Test successful numeric validation."""
        validate_numeric_only("123")
        validate_numeric_only("0")

    def test_validate_numeric_only_failure(self) -> None:
        """Test numeric validation failure."""
        invalid_strings = ["hello", "123.45", "12a3", ""]

        for string in invalid_strings:
            with pytest.raises(ValidationError) as exc_info:
                validate_numeric_only(string)
            assert "numeric" in str(exc_info.value)


class TestValidateCase:
    """Test case validation."""

    def test_validate_case_upper_success(self) -> None:
        """Test successful uppercase validation."""
        validate_case("HELLO", "upper")

    def test_validate_case_upper_failure(self) -> None:
        """Test uppercase validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_case("hello", "upper")
        assert "upper" in str(exc_info.value)

    def test_validate_case_lower_success(self) -> None:
        """Test successful lowercase validation."""
        validate_case("hello", "lower")

    def test_validate_case_title_success(self) -> None:
        """Test successful title case validation."""
        validate_case("Hello World", "title")

    def test_validate_case_invalid_case_type(self) -> None:
        """Test invalid case type."""
        with pytest.raises(ValueError):
            validate_case("hello", "invalid")


class TestValidateNoLeadingTrailingWhitespace:
    """Test whitespace validation."""

    def test_validate_no_whitespace_success(self) -> None:
        """Test successful whitespace validation."""
        validate_no_leading_trailing_whitespace("hello")
        validate_no_leading_trailing_whitespace("hello world")

    def test_validate_no_whitespace_failure(self) -> None:
        """Test whitespace validation failure."""
        invalid_strings = [" hello", "hello ", " hello ", "\thello", "hello\n"]

        for string in invalid_strings:
            with pytest.raises(ValidationError) as exc_info:
                validate_no_leading_trailing_whitespace(string)
            assert "whitespace" in str(exc_info.value)


class TestSanitizeUnicode:
    """Test Unicode sanitization."""

    def test_sanitize_unicode_success(self) -> None:
        """Test Unicode normalization."""
        # Test with combining characters
        input_str = "café"  # With combining accent
        result = sanitize_unicode(input_str)
        assert isinstance(result, str)

    def test_sanitize_unicode_non_string(self) -> None:
        """Test Unicode sanitization with non-string."""
        # The function should only accept strings, test that it raises TypeError
        with pytest.raises(TypeError):
            sanitize_unicode(123)  # type: ignore[arg-type]


class TestCustomMessages:
    """Test custom error messages."""

    def test_custom_messages(self) -> None:
        """Test validation with custom error messages."""
        custom_messages = {"required": "Custom required message"}

        with pytest.raises(ValidationError) as exc_info:
            validate_required(None, custom_messages=custom_messages)
        assert "Custom required message" in str(exc_info.value)


class TestAsyncValidators:
    """Test async validator functions."""

    @pytest.mark.asyncio
    async def test_validate_required_async_success(self) -> None:
        """Test successful async required validation."""
        await validate_required_async("hello")  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_required_async_failure(self) -> None:
        """Test async required validation failure."""
        with pytest.raises(ValidationError):
            await validate_required_async(None)

    @pytest.mark.asyncio
    async def test_validate_email_async_success(self) -> None:
        """Test successful async email validation."""
        await validate_email_async("user@example.com")  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_email_async_failure(self) -> None:
        """Test async email validation failure."""
        with pytest.raises(ValidationError):
            await validate_email_async("not-an-email")

    @pytest.mark.asyncio
    async def test_validate_url_async_success(self) -> None:
        """Test successful async URL validation."""
        await validate_url_async("https://example.com")  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_phone_async_success(self) -> None:
        """Test successful async phone validation."""
        await validate_phone_async("+1234567890")  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_uuid_async_success(self) -> None:
        """Test successful async UUID validation."""
        await validate_uuid_async(
            "550e8400-e29b-41d4-a716-446655440000"
        )  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_credit_card_async_success(self) -> None:
        """Test successful async credit card validation."""
        await validate_credit_card_async("4532015112830366")  # Should not raise
