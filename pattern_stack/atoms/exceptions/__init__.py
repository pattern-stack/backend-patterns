"""Custom exception classes for the application.

This module provides a hierarchy of exceptions for different error scenarios.
All exceptions inherit from BaseAppException and include HTTP status codes
and error codes for API responses.
"""

from typing import Any


class BaseAppError(Exception):
    """Base exception class for all application exceptions.

    Attributes:
        message: Human-readable error message
        error_code: Machine-readable error code for API responses
        status_code: HTTP status code
        details: Optional dictionary with additional error details
    """

    def __init__(
        self,
        message: str,
        error_code: str = "APP_ERROR",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ):
        """Initialize base exception.

        Args:
            message: Error message
            error_code: Error code for API responses
            status_code: HTTP status code
            details: Additional error details
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details

    def to_dict(self) -> dict[str, Any]:
        """Convert exception to dictionary for API responses.

        Returns:
            Dictionary representation of the exception
        """
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
            "status_code": self.status_code,
        }


class NotFoundError(BaseAppError):
    """Exception raised when a requested resource is not found."""

    def __init__(
        self,
        message: str,
        resource_type: str | None = None,
        resource_id: str | None = None,
        details: dict[str, Any] | None = None,
    ):
        """Initialize NotFoundError.

        Args:
            message: Error message or resource type
            resource_type: Type of resource that wasn't found
            resource_id: ID of the resource that wasn't found
            details: Additional error details
        """
        # If resource_type is provided, enhance the message
        if resource_type and message == resource_type:
            message = f"{resource_type} not found"

        # Build details if resource info is provided
        if resource_type or resource_id:
            if details is None:
                details = {}
            if resource_type:
                details["resource_type"] = resource_type
            if resource_id:
                details["resource_id"] = resource_id

        super().__init__(
            message=message, error_code="NOT_FOUND", status_code=404, details=details
        )


class PermissionError(BaseAppError):
    """Exception raised when user lacks required permissions."""

    def __init__(
        self,
        message: str,
        action: str | None = None,
        resource: str | None = None,
        required_permission: str | None = None,
        details: dict[str, Any] | None = None,
    ):
        """Initialize PermissionError.

        Args:
            message: Error message
            action: Action that was attempted
            resource: Resource the action was attempted on
            required_permission: Permission that was required
            details: Additional error details
        """
        # Build details if permission info is provided
        if action or resource or required_permission:
            if details is None:
                details = {}
            if action:
                details["action"] = action
            if resource:
                details["resource"] = resource
            if required_permission:
                details["required_permission"] = required_permission

        super().__init__(
            message=message,
            error_code="PERMISSION_DENIED",
            status_code=403,
            details=details,
        )


class ValidationError(BaseAppError):
    """Exception raised when input validation fails."""

    def __init__(
        self,
        message: str,
        field_errors: dict[str, list[str]] | None = None,
        field: str | None = None,
        value: Any | None = None,
        constraint: str | None = None,
        details: dict[str, Any] | None = None,
    ):
        """Initialize ValidationError.

        Args:
            message: Error message
            field_errors: Dictionary of field names to error messages
            field: Single field that failed validation
            value: Value that failed validation
            constraint: Constraint that was violated
            details: Additional error details
        """
        # Build details based on provided parameters
        if details is None:
            details = {}

        if field_errors:
            details["field_errors"] = field_errors
        elif field or value is not None or constraint:
            # Single field validation error
            if field:
                details["field"] = field
            if value is not None:
                details["value"] = value
            if constraint:
                details["constraint"] = constraint

        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=422,
            details=details if details else None,
        )


class BusinessRuleError(BaseAppError):
    """Exception raised when a business rule is violated."""

    def __init__(
        self,
        message: str,
        rule: str | None = None,
        current_value: Any | None = None,
        limit: Any | None = None,
        details: dict[str, Any] | None = None,
        **kwargs: Any,
    ):
        """Initialize BusinessRuleError.

        Args:
            message: Error message
            rule: Business rule that was violated
            current_value: Current value that violates the rule
            limit: Limit that was exceeded
            details: Additional error details
            **kwargs: Additional rule-specific details
        """
        # Build details from parameters
        if details is None:
            details = {}

        if rule:
            details["rule"] = rule
        if current_value is not None:
            details["current_value"] = current_value
        if limit is not None:
            details["limit"] = limit

        # Add any additional kwargs to details
        details.update(kwargs)

        super().__init__(
            message=message,
            error_code="BUSINESS_RULE_ERROR",
            status_code=400,
            details=details if details else None,
        )


class ConflictError(BaseAppError):
    """Exception raised when a resource conflict occurs."""

    def __init__(
        self,
        message: str,
        resource_type: str | None = None,
        conflicting_field: str | None = None,
        conflicting_value: Any | None = None,
        existing_id: str | None = None,
        attempted_action: str | None = None,
        details: dict[str, Any] | None = None,
    ):
        """Initialize ConflictError.

        Args:
            message: Error message
            resource_type: Type of resource in conflict
            conflicting_field: Field that has the conflict
            conflicting_value: Value that conflicts
            existing_id: ID of existing resource
            attempted_action: Action that was attempted
            details: Additional error details
        """
        # Build details from parameters
        if details is None:
            details = {}

        if resource_type:
            details["resource_type"] = resource_type
        if conflicting_field:
            details["conflicting_field"] = conflicting_field
        if conflicting_value is not None:
            details["conflicting_value"] = conflicting_value
        if existing_id:
            details["existing_id"] = existing_id
        if attempted_action:
            details["attempted_action"] = attempted_action

        super().__init__(
            message=message,
            error_code="CONFLICT",
            status_code=409,
            details=details if details else None,
        )


# Export all exception classes
__all__ = [
    "BaseAppError",
    "BusinessRuleError",
    "ConflictError",
    "NotFoundError",
    "PermissionError",
    "ValidationError",
]
