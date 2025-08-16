"""API exception handling utilities."""

from typing import Any

from fastapi import HTTPException, status
from pydantic import ValidationError


class APIException(Exception):  # noqa: N818
    """Base exception class for API errors."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code: str = "INTERNAL_SERVER_ERROR",
        details: dict[str, Any] | None = None,
    ) -> None:
        """Initialize API exception.

        Args:
            message: Human-readable error message
            status_code: HTTP status code
            error_code: Machine-readable error code
            details: Additional error details
        """
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details

    def __str__(self) -> str:
        """String representation of the exception."""
        return f"APIException({self.status_code}): {self.error_code} - {self.message}"


class BadRequestException(APIException):
    """Exception for 400 Bad Request errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="BAD_REQUEST",
            details=details,
        )


class UnauthorizedException(APIException):
    """Exception for 401 Unauthorized errors."""

    def __init__(
        self,
        message: str = "Authentication required",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="UNAUTHORIZED",
            details=details,
        )


class ForbiddenException(APIException):
    """Exception for 403 Forbidden errors."""

    def __init__(
        self, message: str = "Access denied", details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            error_code="FORBIDDEN",
            details=details,
        )


class NotFoundException(APIException):
    """Exception for 404 Not Found errors."""

    def __init__(
        self, message: str = "Resource not found", details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="NOT_FOUND",
            details=details,
        )


class ConflictException(APIException):
    """Exception for 409 Conflict errors."""

    def __init__(
        self, message: str = "Resource conflict", details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code="CONFLICT",
            details=details,
        )


class UnprocessableEntityException(APIException):
    """Exception for 422 Unprocessable Entity errors."""

    def __init__(
        self,
        message: str = "Unprocessable entity",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="UNPROCESSABLE_ENTITY",
            details=details,
        )


class TooManyRequestsException(APIException):
    """Exception for 429 Too Many Requests errors."""

    def __init__(
        self,
        message: str = "Too many requests",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            error_code="TOO_MANY_REQUESTS",
            details=details,
        )


class InternalServerErrorException(APIException):
    """Exception for 500 Internal Server Error."""

    def __init__(
        self,
        message: str = "Internal server error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="INTERNAL_SERVER_ERROR",
            details=details,
        )


class ValidationException(APIException):
    """Exception for validation errors with detailed error list."""

    def __init__(
        self,
        message: str = "Validation failed",
        errors: list[dict[str, Any]] | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="VALIDATION_ERROR",
            details=details,
        )
        self.errors = errors or []


def create_error_response(
    message: str,
    status_code: int,
    error_code: str,
    details: dict[str, Any] | None = None,
    errors: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Create standardized error response dictionary.

    Args:
        message: Error message
        status_code: HTTP status code
        error_code: Machine-readable error code
        details: Additional error details
        errors: List of validation errors

    Returns:
        Standardized error response dictionary
    """
    error_response = {
        "error": {"message": message, "code": error_code, "status_code": status_code}
    }

    if details is not None:
        error_response["error"]["details"] = details

    if errors is not None:
        error_response["error"]["errors"] = errors

    return error_response


def handle_api_exception(exception: APIException) -> HTTPException:
    """Convert API exception to FastAPI HTTPException.

    Args:
        exception: API exception to convert

    Returns:
        FastAPI HTTPException with standardized error response
    """
    error_response = create_error_response(
        message=exception.message,
        status_code=exception.status_code,
        error_code=exception.error_code,
        details=exception.details,
    )

    if isinstance(exception, ValidationException):
        error_response["error"]["errors"] = exception.errors

    return HTTPException(status_code=exception.status_code, detail=error_response)


def handle_pydantic_validation_error(exception: ValidationError) -> HTTPException:
    """Convert Pydantic validation error to standardized error response.

    Args:
        exception: Pydantic ValidationError

    Returns:
        FastAPI HTTPException with validation error details
    """
    errors = []
    for error in exception.errors():
        field_path = ".".join(str(loc) for loc in error["loc"])
        errors.append(
            {
                "field": field_path,
                "message": error["msg"],
                "type": error["type"],
                "input": error.get("input"),
            }
        )

    error_response = create_error_response(
        message="Validation failed",
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        error_code="VALIDATION_ERROR",
        errors=errors,
    )

    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=error_response
    )


def handle_unexpected_error(exception: Exception, debug: bool = False) -> HTTPException:
    """Handle unexpected errors with optional debug information.

    Args:
        exception: The unexpected exception
        debug: Whether to include debug information in response

    Returns:
        FastAPI HTTPException with error details
    """
    details = None
    if debug:
        details = {
            "exception_type": type(exception).__name__,
            "exception_message": str(exception),
        }

    error_response = create_error_response(
        message="An unexpected error occurred",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code="INTERNAL_SERVER_ERROR",
        details=details,
    )

    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=error_response
    )
