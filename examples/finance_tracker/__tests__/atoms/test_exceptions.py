"""Tests for Finance Tracker exception hierarchy."""

from typing import Any

import pytest
from fastapi import status

from examples.finance_tracker.atoms.exceptions import (
    AuthorizationError,
    BusinessRuleError,
    FinanceTrackerError,
    NotFoundError,
    ValidationError,
)
from pattern_stack.atoms.api.exceptions import (
    BadRequestException,
    ForbiddenException,
    NotFoundException,
    UnprocessableEntityException,
)


class TestFinanceTrackerError:
    """Test base FinanceTrackerError class."""

    def test_initialization_with_message_only(self) -> None:
        """Test exception can be initialized with just a message."""
        exc = FinanceTrackerError(message="Something went wrong")

        assert exc.message == "Something went wrong"
        assert exc.details is None
        assert str(exc) == "FinanceTrackerError: Something went wrong"

    def test_initialization_with_details(self) -> None:
        """Test exception can be initialized with message and details."""
        details: dict[str, Any] = {"user_id": "123", "action": "delete"}
        exc = FinanceTrackerError(message="Operation failed", details=details)

        assert exc.message == "Operation failed"
        assert exc.details == details
        assert "user_id" in str(exc)
        assert "123" in str(exc)

    def test_string_representation_without_details(self) -> None:
        """Test string representation when no details are provided."""
        exc = FinanceTrackerError(message="Error message")
        assert str(exc) == "FinanceTrackerError: Error message"

    def test_string_representation_with_details(self) -> None:
        """Test string representation includes details."""
        exc = FinanceTrackerError(message="Error message", details={"key": "value"})
        result = str(exc)
        assert "FinanceTrackerError" in result
        assert "Error message" in result
        assert "key" in result
        assert "value" in result

    def test_can_be_raised_and_caught(self) -> None:
        """Test exception can be raised and caught."""
        with pytest.raises(FinanceTrackerError) as exc_info:
            raise FinanceTrackerError(message="Test error")

        assert exc_info.value.message == "Test error"

    def test_inheritance_from_exception(self) -> None:
        """Test that FinanceTrackerError inherits from Exception."""
        exc = FinanceTrackerError(message="Test")
        assert isinstance(exc, Exception)


class TestNotFoundError:
    """Test NotFoundError exception class."""

    def test_initialization_with_default_message(self) -> None:
        """Test exception uses default message when none provided."""
        exc = NotFoundError()

        assert exc.message == "Resource not found"
        # Details can be None or {} when not provided
        assert exc.details is None or exc.details == {}

    def test_initialization_with_custom_message(self) -> None:
        """Test exception accepts custom message."""
        exc = NotFoundError(message="Account not found")

        assert exc.message == "Account not found"
        # Details can be None or {} when not provided
        assert exc.details is None or exc.details == {}

    def test_initialization_with_details(self) -> None:
        """Test exception accepts details dictionary."""
        details = {"account_id": "abc-123", "resource_type": "account"}
        exc = NotFoundError(message="Account not found", details=details)

        assert exc.message == "Account not found"
        assert exc.details == details

    def test_inherits_from_base_exceptions(self) -> None:
        """Test NotFoundError inherits from both base exception types."""
        exc = NotFoundError()

        assert isinstance(exc, FinanceTrackerError)
        assert isinstance(exc, NotFoundException)
        assert isinstance(exc, Exception)

    def test_has_correct_http_status_code(self) -> None:
        """Test exception maps to 404 HTTP status code."""
        exc = NotFoundError()

        assert exc.status_code == status.HTTP_404_NOT_FOUND
        assert exc.status_code == 404

    def test_can_be_caught_as_finance_tracker_exception(self) -> None:
        """Test exception can be caught as base FinanceTrackerError."""
        with pytest.raises(FinanceTrackerError):
            raise NotFoundError(message="Resource missing")

    def test_can_be_caught_as_not_found_exception(self) -> None:
        """Test exception can be caught as Pattern Stack NotFoundException."""
        with pytest.raises(NotFoundException):
            raise NotFoundError(message="Resource missing")


class TestValidationError:
    """Test ValidationError exception class."""

    def test_initialization_with_default_message(self) -> None:
        """Test exception uses default message when none provided."""
        exc = ValidationError()

        assert exc.message == "Validation failed"
        # Details can be None or {} when not provided
        assert exc.details is None or exc.details == {}

    def test_initialization_with_custom_message(self) -> None:
        """Test exception accepts custom message."""
        exc = ValidationError(message="Invalid email format")

        assert exc.message == "Invalid email format"
        # Details can be None or {} when not provided
        assert exc.details is None or exc.details == {}

    def test_initialization_with_details(self) -> None:
        """Test exception accepts details dictionary."""
        details = {"field": "amount", "value": -100, "constraint": "positive"}
        exc = ValidationError(message="Amount must be positive", details=details)

        assert exc.message == "Amount must be positive"
        assert exc.details == details

    def test_inherits_from_base_exceptions(self) -> None:
        """Test ValidationError inherits from both base exception types."""
        exc = ValidationError()

        assert isinstance(exc, FinanceTrackerError)
        assert isinstance(exc, BadRequestException)
        assert isinstance(exc, Exception)

    def test_has_correct_http_status_code(self) -> None:
        """Test exception maps to 400 HTTP status code."""
        exc = ValidationError()

        assert exc.status_code == status.HTTP_400_BAD_REQUEST
        assert exc.status_code == 400

    def test_can_be_caught_as_finance_tracker_exception(self) -> None:
        """Test exception can be caught as base FinanceTrackerError."""
        with pytest.raises(FinanceTrackerError):
            raise ValidationError(message="Invalid input")

    def test_can_be_caught_as_bad_request_exception(self) -> None:
        """Test exception can be caught as Pattern Stack BadRequestException."""
        with pytest.raises(BadRequestException):
            raise ValidationError(message="Invalid input")


class TestBusinessRuleError:
    """Test BusinessRuleError exception class."""

    def test_initialization_with_default_message(self) -> None:
        """Test exception uses default message when none provided."""
        exc = BusinessRuleError()

        assert exc.message == "Business rule violation"
        # Details can be None or {} when not provided
        assert exc.details is None or exc.details == {}

    def test_initialization_with_custom_message(self) -> None:
        """Test exception accepts custom message."""
        exc = BusinessRuleError(message="Insufficient funds")

        assert exc.message == "Insufficient funds"
        # Details can be None or {} when not provided
        assert exc.details is None or exc.details == {}

    def test_initialization_with_details(self) -> None:
        """Test exception accepts details dictionary."""
        details = {
            "available_balance": 50.00,
            "transaction_amount": 100.00,
            "account_id": "account-123",
        }
        exc = BusinessRuleError(message="Insufficient funds", details=details)

        assert exc.message == "Insufficient funds"
        assert exc.details == details

    def test_inherits_from_base_exceptions(self) -> None:
        """Test BusinessRuleError inherits from both base exception types."""
        exc = BusinessRuleError()

        assert isinstance(exc, FinanceTrackerError)
        assert isinstance(exc, UnprocessableEntityException)
        assert isinstance(exc, Exception)

    def test_has_correct_http_status_code(self) -> None:
        """Test exception maps to 422 HTTP status code."""
        exc = BusinessRuleError()

        assert exc.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert exc.status_code == 422

    def test_can_be_caught_as_finance_tracker_exception(self) -> None:
        """Test exception can be caught as base FinanceTrackerError."""
        with pytest.raises(FinanceTrackerError):
            raise BusinessRuleError(message="Rule violated")

    def test_can_be_caught_as_unprocessable_entity_exception(self) -> None:
        """Test exception can be caught as Pattern Stack UnprocessableEntityException."""
        with pytest.raises(UnprocessableEntityException):
            raise BusinessRuleError(message="Rule violated")


class TestAuthorizationError:
    """Test AuthorizationError exception class."""

    def test_initialization_with_default_message(self) -> None:
        """Test exception uses default message when none provided."""
        exc = AuthorizationError()

        assert exc.message == "Access denied"
        # Details can be None or {} when not provided
        assert exc.details is None or exc.details == {}

    def test_initialization_with_custom_message(self) -> None:
        """Test exception accepts custom message."""
        exc = AuthorizationError(message="User lacks household access")

        assert exc.message == "User lacks household access"
        # Details can be None or {} when not provided
        assert exc.details is None or exc.details == {}

    def test_initialization_with_details(self) -> None:
        """Test exception accepts details dictionary."""
        details = {
            "user_id": "user-123",
            "household_id": "household-456",
            "required_role": "member",
        }
        exc = AuthorizationError(message="User does not have access", details=details)

        assert exc.message == "User does not have access"
        assert exc.details == details

    def test_inherits_from_base_exceptions(self) -> None:
        """Test AuthorizationError inherits from both base exception types."""
        exc = AuthorizationError()

        assert isinstance(exc, FinanceTrackerError)
        assert isinstance(exc, ForbiddenException)
        assert isinstance(exc, Exception)

    def test_has_correct_http_status_code(self) -> None:
        """Test exception maps to 403 HTTP status code."""
        exc = AuthorizationError()

        assert exc.status_code == status.HTTP_403_FORBIDDEN
        assert exc.status_code == 403

    def test_can_be_caught_as_finance_tracker_exception(self) -> None:
        """Test exception can be caught as base FinanceTrackerError."""
        with pytest.raises(FinanceTrackerError):
            raise AuthorizationError(message="Access denied")

    def test_can_be_caught_as_forbidden_exception(self) -> None:
        """Test exception can be caught as Pattern Stack ForbiddenException."""
        with pytest.raises(ForbiddenException):
            raise AuthorizationError(message="Access denied")


class TestExceptionHierarchy:
    """Test the overall exception hierarchy and polymorphism."""

    def test_all_custom_exceptions_inherit_from_base(self) -> None:
        """Test all custom exceptions inherit from FinanceTrackerError."""
        exceptions = [
            NotFoundError(),
            ValidationError(),
            BusinessRuleError(),
            AuthorizationError(),
        ]

        for exc in exceptions:
            assert isinstance(exc, FinanceTrackerError)

    def test_can_catch_all_with_base_exception(self) -> None:
        """Test can catch any finance tracker exception with base class."""
        exceptions = [
            NotFoundError(message="Not found"),
            ValidationError(message="Invalid"),
            BusinessRuleError(message="Rule broken"),
            AuthorizationError(message="Forbidden"),
        ]

        for exc in exceptions:
            with pytest.raises(FinanceTrackerError):
                raise exc

    def test_each_exception_has_unique_status_code(self) -> None:
        """Test each exception type maps to a different HTTP status code."""
        # Test NotFoundError
        assert NotFoundError().status_code == 404
        # Test ValidationError
        assert ValidationError().status_code == 400
        # Test BusinessRuleError
        assert BusinessRuleError().status_code == 422
        # Test AuthorizationError
        assert AuthorizationError().status_code == 403

    def test_exception_details_preserved_through_inheritance(self) -> None:
        """Test exception details are preserved regardless of catch type."""
        details = {"key": "value", "number": 42}

        exc = NotFoundError(message="Test", details=details)

        # Should have details when caught as any exception type
        with pytest.raises(FinanceTrackerError) as exc_info:
            raise exc

        assert exc_info.value.details == details

    def test_pattern_stack_exception_attributes_available(self) -> None:
        """Test Pattern Stack exception attributes are accessible."""
        exc = ValidationError(message="Test validation")

        # Should have Pattern Stack exception attributes
        assert hasattr(exc, "status_code")
        assert hasattr(exc, "error_code")
        assert hasattr(exc, "message")
        assert hasattr(exc, "details")

        assert exc.error_code == "BAD_REQUEST"

    @pytest.mark.parametrize(
        "exception_class,expected_error_code",
        [
            (NotFoundError, "NOT_FOUND"),
            (ValidationError, "BAD_REQUEST"),
            (BusinessRuleError, "UNPROCESSABLE_ENTITY"),
            (AuthorizationError, "FORBIDDEN"),
        ],
    )
    def test_error_codes_match_pattern_stack(
        self, exception_class: type, expected_error_code: str
    ) -> None:
        """Test error codes from Pattern Stack are preserved."""
        exc = exception_class()
        assert exc.error_code == expected_error_code
