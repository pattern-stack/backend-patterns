"""Exception hierarchy for Finance Tracker application.

This module provides a comprehensive exception hierarchy that maps business errors
to appropriate HTTP status codes. All exceptions inherit from both the base
FinanceTrackerError and appropriate Pattern Stack API exceptions to ensure
proper HTTP response handling.

Exception Hierarchy:
    FinanceTrackerError (base)
    ├── NotFoundError (404 - Resource not found)
    ├── ValidationError (400 - Invalid input)
    ├── BusinessRuleError (422 - Business logic violation)
    └── AuthorizationError (403 - Permission denied)

Usage Examples:
    # Resource not found
    raise NotFoundError(
        message="Account not found",
        details={"account_id": "123e4567-e89b-12d3-a456-426614174000"}
    )

    # Input validation failure
    raise ValidationError(
        message="Invalid transaction amount",
        details={"amount": -100.00, "reason": "Amount must be positive"}
    )

    # Business rule violation
    raise BusinessRuleError(
        message="Insufficient funds for transaction",
        details={
            "available_balance": 50.00,
            "transaction_amount": 100.00,
            "account_id": "123e4567-e89b-12d3-a456-426614174000"
        }
    )

    # Authorization failure
    raise AuthorizationError(
        message="User does not have access to this household",
        details={
            "user_id": "user-123",
            "household_id": "household-456"
        }
    )
"""

from typing import Any

from pattern_stack.atoms.api.exceptions import (
    BadRequestException,
    ForbiddenException,
    NotFoundException,
    UnprocessableEntityException,
)


class FinanceTrackerError(Exception):
    """Base exception class for all Finance Tracker operations.

    This serves as the root of the finance tracker exception hierarchy,
    allowing consumers to catch all finance tracker-specific errors with
    a single except clause if needed.

    Attributes:
        message: Human-readable error message describing what went wrong
        details: Optional dictionary containing additional context about the error
    """

    def __init__(
        self,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Initialize finance tracker exception.

        Args:
            message: Human-readable error message
            details: Optional dictionary with additional error context
        """
        super().__init__(message)
        self.message = message
        # Keep details as None to match Pattern Stack APIException behavior
        self.details = details

    def __str__(self) -> str:
        """String representation of the exception."""
        if self.details:
            return (
                f"{self.__class__.__name__}: {self.message} (details: {self.details})"
            )
        return f"{self.__class__.__name__}: {self.message}"


class NotFoundError(FinanceTrackerError, NotFoundException):
    """Exception raised when a requested resource cannot be found.

    Maps to HTTP 404 Not Found. Use this when a user requests a specific
    resource by ID or other identifier and it doesn't exist in the database.

    Examples:
        - Account with given ID not found
        - Transaction not found
        - Category not found
        - Household not found
        - User not found

    Usage:
        >>> raise NotFoundError(
        ...     message="Account not found",
        ...     details={"account_id": "abc-123"}
        ... )
    """

    def __init__(
        self,
        message: str = "Resource not found",
        details: dict[str, Any] | None = None,
    ) -> None:
        """Initialize not found exception.

        Args:
            message: Human-readable error message (default: "Resource not found")
            details: Optional dictionary with resource identifiers
        """
        FinanceTrackerError.__init__(self, message=message, details=details)
        NotFoundException.__init__(self, message=message, details=details)


class ValidationError(FinanceTrackerError, BadRequestException):
    """Exception raised when input validation fails.

    Maps to HTTP 400 Bad Request. Use this when the user provides invalid
    input data that fails validation rules (format, type, constraints).

    Examples:
        - Invalid email format
        - Negative transaction amount
        - Missing required fields
        - Invalid date format
        - String exceeds maximum length

    Usage:
        >>> raise ValidationError(
        ...     message="Transaction amount must be positive",
        ...     details={"amount": -100.00, "field": "amount"}
        ... )
    """

    def __init__(
        self,
        message: str = "Validation failed",
        details: dict[str, Any] | None = None,
    ) -> None:
        """Initialize validation exception.

        Args:
            message: Human-readable error message (default: "Validation failed")
            details: Optional dictionary with validation failure details
        """
        FinanceTrackerError.__init__(self, message=message, details=details)
        BadRequestException.__init__(self, message=message, details=details)


class BusinessRuleError(FinanceTrackerError, UnprocessableEntityException):
    """Exception raised when a business rule is violated.

    Maps to HTTP 422 Unprocessable Entity. Use this when the input data is
    valid in format but violates business logic rules specific to the
    finance tracker domain.

    Examples:
        - Insufficient funds for a transaction
        - Cannot delete account with existing transactions
        - Cannot assign transaction to deleted category
        - Budget limit exceeded
        - Duplicate account name within household

    Usage:
        >>> raise BusinessRuleError(
        ...     message="Insufficient funds for transaction",
        ...     details={
        ...         "available_balance": 50.00,
        ...         "transaction_amount": 100.00,
        ...         "account_id": "account-123"
        ...     }
        ... )
    """

    def __init__(
        self,
        message: str = "Business rule violation",
        details: dict[str, Any] | None = None,
    ) -> None:
        """Initialize business rule exception.

        Args:
            message: Human-readable error message (default: "Business rule violation")
            details: Optional dictionary with business rule context
        """
        FinanceTrackerError.__init__(self, message=message, details=details)
        UnprocessableEntityException.__init__(self, message=message, details=details)


class AuthorizationError(FinanceTrackerError, ForbiddenException):
    """Exception raised when authorization fails.

    Maps to HTTP 403 Forbidden. Use this when a user is authenticated but
    doesn't have permission to perform the requested operation on the
    specified resource.

    Examples:
        - User attempting to access another user's account
        - User attempting to modify household they don't belong to
        - User attempting to delete transaction they don't own
        - User with read-only access attempting to create/update

    Usage:
        >>> raise AuthorizationError(
        ...     message="User does not have access to this household",
        ...     details={
        ...         "user_id": "user-123",
        ...         "household_id": "household-456",
        ...         "required_role": "member"
        ...     }
        ... )
    """

    def __init__(
        self,
        message: str = "Access denied",
        details: dict[str, Any] | None = None,
    ) -> None:
        """Initialize authorization exception.

        Args:
            message: Human-readable error message (default: "Access denied")
            details: Optional dictionary with authorization context
        """
        FinanceTrackerError.__init__(self, message=message, details=details)
        ForbiddenException.__init__(self, message=message, details=details)
