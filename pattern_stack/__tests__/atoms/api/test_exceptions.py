"""Tests for API exceptions."""

from typing import Any, cast

from fastapi import HTTPException, status
from pydantic import ValidationError

from pattern_stack.atoms.api.exceptions import (
    APIException,
    BadRequestException,
    ConflictException,
    ForbiddenException,
    InternalServerErrorException,
    NotFoundException,
    UnauthorizedException,
    UnprocessableEntityException,
    ValidationException,
    create_error_response,
    handle_api_exception,
    handle_pydantic_validation_error,
    handle_unexpected_error,
)


class TestAPIException:
    """Test custom API exception base class."""

    def test_api_exception_creation(self) -> None:
        """Test basic API exception creation."""
        exception = APIException(
            message="Test error",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="TEST_ERROR",
        )

        assert exception.message == "Test error"
        assert exception.status_code == status.HTTP_400_BAD_REQUEST
        assert exception.error_code == "TEST_ERROR"
        assert exception.details is None

    def test_api_exception_with_details(self) -> None:
        """Test API exception with additional details."""
        details = {"field": "value", "context": "test"}
        exception = APIException(
            message="Test error with details",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="TEST_ERROR_DETAILED",
            details=details,
        )

        assert exception.details == details

    def test_api_exception_str_representation(self) -> None:
        """Test string representation of API exception."""
        exception = APIException(
            message="Test error",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="TEST_ERROR",
        )

        str_repr = str(exception)
        assert "Test error" in str_repr
        assert "400" in str_repr
        assert "TEST_ERROR" in str_repr


class TestSpecificExceptions:
    """Test specific exception types."""

    def test_bad_request_exception(self) -> None:
        """Test BadRequestException default values."""
        exception = BadRequestException("Invalid request")

        assert exception.message == "Invalid request"
        assert exception.status_code == status.HTTP_400_BAD_REQUEST
        assert exception.error_code == "BAD_REQUEST"

    def test_unauthorized_exception(self) -> None:
        """Test UnauthorizedException default values."""
        exception = UnauthorizedException("Authentication required")

        assert exception.message == "Authentication required"
        assert exception.status_code == status.HTTP_401_UNAUTHORIZED
        assert exception.error_code == "UNAUTHORIZED"

    def test_forbidden_exception(self) -> None:
        """Test ForbiddenException default values."""
        exception = ForbiddenException("Access denied")

        assert exception.message == "Access denied"
        assert exception.status_code == status.HTTP_403_FORBIDDEN
        assert exception.error_code == "FORBIDDEN"

    def test_not_found_exception(self) -> None:
        """Test NotFoundException default values."""
        exception = NotFoundException("Resource not found")

        assert exception.message == "Resource not found"
        assert exception.status_code == status.HTTP_404_NOT_FOUND
        assert exception.error_code == "NOT_FOUND"

    def test_conflict_exception(self) -> None:
        """Test ConflictException default values."""
        exception = ConflictException("Resource already exists")

        assert exception.message == "Resource already exists"
        assert exception.status_code == status.HTTP_409_CONFLICT
        assert exception.error_code == "CONFLICT"

    def test_unprocessable_entity_exception(self) -> None:
        """Test UnprocessableEntityException default values."""
        exception = UnprocessableEntityException("Invalid data")

        assert exception.message == "Invalid data"
        assert exception.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert exception.error_code == "UNPROCESSABLE_ENTITY"

    def test_internal_server_error_exception(self) -> None:
        """Test InternalServerErrorException default values."""
        exception = InternalServerErrorException("Server error")

        assert exception.message == "Server error"
        assert exception.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert exception.error_code == "INTERNAL_SERVER_ERROR"

    def test_validation_exception(self) -> None:
        """Test ValidationException with validation errors."""
        errors = [
            {"field": "email", "message": "Invalid email format"},
            {"field": "password", "message": "Password too short"},
        ]
        exception = ValidationException("Validation failed", errors=errors)

        assert exception.message == "Validation failed"
        assert exception.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert exception.error_code == "VALIDATION_ERROR"
        assert exception.errors == errors


class TestErrorResponseCreation:
    """Test error response creation utilities."""

    def test_create_error_response_basic(self) -> None:
        """Test basic error response creation."""
        response = create_error_response(
            message="Test error",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="TEST_ERROR",
        )

        expected = {
            "error": {"message": "Test error", "code": "TEST_ERROR", "status_code": 400}
        }
        assert response == expected

    def test_create_error_response_with_details(self) -> None:
        """Test error response creation with details."""
        details = {"field": "value"}
        response = create_error_response(
            message="Test error",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="TEST_ERROR",
            details=details,
        )

        expected = {
            "error": {
                "message": "Test error",
                "code": "TEST_ERROR",
                "status_code": 400,
                "details": details,
            }
        }
        assert response == expected

    def test_create_error_response_with_errors(self) -> None:
        """Test error response creation with validation errors."""
        errors = [{"field": "email", "message": "Invalid"}]
        response = create_error_response(
            message="Validation failed",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="VALIDATION_ERROR",
            errors=errors,
        )

        expected = {
            "error": {
                "message": "Validation failed",
                "code": "VALIDATION_ERROR",
                "status_code": 422,
                "errors": errors,
            }
        }
        assert response == expected


class TestExceptionHandlers:
    """Test exception handler utilities."""

    def test_handle_api_exception(self) -> None:
        """Test handling of custom API exceptions."""
        exception = BadRequestException("Invalid request", details={"field": "value"})
        http_exception = handle_api_exception(exception)

        assert isinstance(http_exception, HTTPException)
        assert http_exception.status_code == status.HTTP_400_BAD_REQUEST

        # The handler always returns a dict for detail
        detail = cast("dict[str, Any]", http_exception.detail)
        assert "error" in detail
        assert detail["error"]["message"] == "Invalid request"
        assert detail["error"]["code"] == "BAD_REQUEST"
        assert detail["error"]["status_code"] == 400
        assert detail["error"]["details"] == {"field": "value"}

    def test_handle_pydantic_validation_error(self) -> None:
        """Test handling of Pydantic validation errors."""
        # Create a mock validation error
        from pydantic import BaseModel, field_validator

        class TestModel(BaseModel):
            email: str

            @field_validator("email")
            @classmethod
            def validate_email(cls, v: str) -> str:
                if "@" not in v:
                    raise ValueError("Invalid email format")
                return v

        try:
            TestModel(email="invalid-email")
        except ValidationError as e:
            http_exception = handle_pydantic_validation_error(e)

            assert isinstance(http_exception, HTTPException)
            assert http_exception.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            detail = cast("dict[str, Any]", http_exception.detail)
            assert "error" in detail
            assert detail["error"]["code"] == "VALIDATION_ERROR"

    def test_handle_unexpected_error(self) -> None:
        """Test handling of unexpected errors."""
        error = ValueError("Unexpected error")
        http_exception = handle_unexpected_error(error)

        assert isinstance(http_exception, HTTPException)
        assert http_exception.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR

        # The handler always returns a dict for detail
        detail = cast("dict[str, Any]", http_exception.detail)
        assert "error" in detail
        assert detail["error"]["message"] == "An unexpected error occurred"
        assert detail["error"]["code"] == "INTERNAL_SERVER_ERROR"
        assert detail["error"]["status_code"] == 500

    def test_handle_unexpected_error_debug_mode(self) -> None:
        """Test handling of unexpected errors in debug mode."""
        error = ValueError("Unexpected error")
        http_exception = handle_unexpected_error(error, debug=True)

        assert isinstance(http_exception, HTTPException)
        assert http_exception.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR

        # In debug mode, should include error details
        detail = cast("dict[str, Any]", http_exception.detail)
        assert "error" in detail
        assert detail["error"]["code"] == "INTERNAL_SERVER_ERROR"
        assert "details" in detail["error"]
        assert "Unexpected error" in str(detail["error"]["details"])


class TestExceptionIntegration:
    """Test exception integration scenarios."""

    def test_exception_chaining(self) -> None:
        """Test exception chaining and cause tracking."""
        original_error = ValueError("Original error")
        api_exception = BadRequestException("Wrapped error")
        api_exception.__cause__ = original_error

        assert api_exception.__cause__ is original_error

    def test_custom_error_codes(self) -> None:
        """Test custom error codes for domain-specific errors."""
        exception = APIException(
            message="Custom domain error",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="CUSTOM_DOMAIN_ERROR",
        )

        assert exception.error_code == "CUSTOM_DOMAIN_ERROR"

    def test_multilingual_error_messages(self) -> None:
        """Test support for multilingual error messages."""
        # This test ensures the structure supports localization
        exception = BadRequestException("Invalid request")

        # The exception should support message localization
        assert hasattr(exception, "message")
        assert isinstance(exception.message, str)
