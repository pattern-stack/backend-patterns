"""Tests for API exceptions."""

import pytest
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

    def test_api_exception_creation(self):
        """Test basic API exception creation."""
        exception = APIException(
            message="Test error",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="TEST_ERROR"
        )
        
        assert exception.message == "Test error"
        assert exception.status_code == status.HTTP_400_BAD_REQUEST
        assert exception.error_code == "TEST_ERROR"
        assert exception.details is None

    def test_api_exception_with_details(self):
        """Test API exception with additional details."""
        details = {"field": "value", "context": "test"}
        exception = APIException(
            message="Test error with details",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="TEST_ERROR_DETAILED",
            details=details
        )
        
        assert exception.details == details

    def test_api_exception_str_representation(self):
        """Test string representation of API exception."""
        exception = APIException(
            message="Test error",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="TEST_ERROR"
        )
        
        str_repr = str(exception)
        assert "Test error" in str_repr
        assert "400" in str_repr
        assert "TEST_ERROR" in str_repr


class TestSpecificExceptions:
    """Test specific exception types."""

    def test_bad_request_exception(self):
        """Test BadRequestException default values."""
        exception = BadRequestException("Invalid request")
        
        assert exception.message == "Invalid request"
        assert exception.status_code == status.HTTP_400_BAD_REQUEST
        assert exception.error_code == "BAD_REQUEST"

    def test_unauthorized_exception(self):
        """Test UnauthorizedException default values."""
        exception = UnauthorizedException("Authentication required")
        
        assert exception.message == "Authentication required"
        assert exception.status_code == status.HTTP_401_UNAUTHORIZED
        assert exception.error_code == "UNAUTHORIZED"

    def test_forbidden_exception(self):
        """Test ForbiddenException default values."""
        exception = ForbiddenException("Access denied")
        
        assert exception.message == "Access denied"
        assert exception.status_code == status.HTTP_403_FORBIDDEN
        assert exception.error_code == "FORBIDDEN"

    def test_not_found_exception(self):
        """Test NotFoundException default values."""
        exception = NotFoundException("Resource not found")
        
        assert exception.message == "Resource not found"
        assert exception.status_code == status.HTTP_404_NOT_FOUND
        assert exception.error_code == "NOT_FOUND"

    def test_conflict_exception(self):
        """Test ConflictException default values."""
        exception = ConflictException("Resource already exists")
        
        assert exception.message == "Resource already exists"
        assert exception.status_code == status.HTTP_409_CONFLICT
        assert exception.error_code == "CONFLICT"

    def test_unprocessable_entity_exception(self):
        """Test UnprocessableEntityException default values."""
        exception = UnprocessableEntityException("Invalid data")
        
        assert exception.message == "Invalid data"
        assert exception.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert exception.error_code == "UNPROCESSABLE_ENTITY"

    def test_internal_server_error_exception(self):
        """Test InternalServerErrorException default values."""
        exception = InternalServerErrorException("Server error")
        
        assert exception.message == "Server error"
        assert exception.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert exception.error_code == "INTERNAL_SERVER_ERROR"

    def test_validation_exception(self):
        """Test ValidationException with validation errors."""
        errors = [
            {"field": "email", "message": "Invalid email format"},
            {"field": "password", "message": "Password too short"}
        ]
        exception = ValidationException("Validation failed", errors=errors)
        
        assert exception.message == "Validation failed"
        assert exception.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert exception.error_code == "VALIDATION_ERROR"
        assert exception.errors == errors


class TestErrorResponseCreation:
    """Test error response creation utilities."""

    def test_create_error_response_basic(self):
        """Test basic error response creation."""
        response = create_error_response(
            message="Test error",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="TEST_ERROR"
        )
        
        expected = {
            "error": {
                "message": "Test error",
                "code": "TEST_ERROR",
                "status_code": 400
            }
        }
        assert response == expected

    def test_create_error_response_with_details(self):
        """Test error response creation with details."""
        details = {"field": "value"}
        response = create_error_response(
            message="Test error",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="TEST_ERROR",
            details=details
        )
        
        expected = {
            "error": {
                "message": "Test error",
                "code": "TEST_ERROR",
                "status_code": 400,
                "details": details
            }
        }
        assert response == expected

    def test_create_error_response_with_errors(self):
        """Test error response creation with validation errors."""
        errors = [{"field": "email", "message": "Invalid"}]
        response = create_error_response(
            message="Validation failed",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="VALIDATION_ERROR",
            errors=errors
        )
        
        expected = {
            "error": {
                "message": "Validation failed",
                "code": "VALIDATION_ERROR",
                "status_code": 422,
                "errors": errors
            }
        }
        assert response == expected


class TestExceptionHandlers:
    """Test exception handler utilities."""

    def test_handle_api_exception(self):
        """Test handling of custom API exceptions."""
        exception = BadRequestException("Invalid request", details={"field": "value"})
        http_exception = handle_api_exception(exception)
        
        assert isinstance(http_exception, HTTPException)
        assert http_exception.status_code == status.HTTP_400_BAD_REQUEST
        
        expected_detail = {
            "error": {
                "message": "Invalid request",
                "code": "BAD_REQUEST",
                "status_code": 400,
                "details": {"field": "value"}
            }
        }
        assert http_exception.detail == expected_detail

    def test_handle_pydantic_validation_error(self):
        """Test handling of Pydantic validation errors."""
        # Create a mock validation error
        from pydantic import BaseModel, field_validator
        
        class TestModel(BaseModel):
            email: str
            
            @field_validator('email')
            @classmethod
            def validate_email(cls, v):
                if '@' not in v:
                    raise ValueError('Invalid email format')
                return v
        
        try:
            TestModel(email="invalid-email")
        except ValidationError as e:
            http_exception = handle_pydantic_validation_error(e)
            
            assert isinstance(http_exception, HTTPException)
            assert http_exception.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            assert "error" in http_exception.detail
            assert http_exception.detail["error"]["code"] == "VALIDATION_ERROR"

    def test_handle_unexpected_error(self):
        """Test handling of unexpected errors."""
        error = ValueError("Unexpected error")
        http_exception = handle_unexpected_error(error)
        
        assert isinstance(http_exception, HTTPException)
        assert http_exception.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        
        expected_detail = {
            "error": {
                "message": "An unexpected error occurred",
                "code": "INTERNAL_SERVER_ERROR",
                "status_code": 500
            }
        }
        assert http_exception.detail == expected_detail

    def test_handle_unexpected_error_debug_mode(self):
        """Test handling of unexpected errors in debug mode."""
        error = ValueError("Unexpected error")
        http_exception = handle_unexpected_error(error, debug=True)
        
        assert isinstance(http_exception, HTTPException)
        assert http_exception.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        
        # In debug mode, should include error details
        detail = http_exception.detail
        assert "error" in detail
        assert detail["error"]["code"] == "INTERNAL_SERVER_ERROR"
        assert "details" in detail["error"]
        assert "Unexpected error" in str(detail["error"]["details"])


class TestExceptionIntegration:
    """Test exception integration scenarios."""

    def test_exception_chaining(self):
        """Test exception chaining and cause tracking."""
        original_error = ValueError("Original error")
        api_exception = BadRequestException("Wrapped error")
        api_exception.__cause__ = original_error
        
        assert api_exception.__cause__ is original_error

    def test_custom_error_codes(self):
        """Test custom error codes for domain-specific errors."""
        exception = APIException(
            message="Custom domain error",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="CUSTOM_DOMAIN_ERROR"
        )
        
        assert exception.error_code == "CUSTOM_DOMAIN_ERROR"

    def test_multilingual_error_messages(self):
        """Test support for multilingual error messages."""
        # This test ensures the structure supports localization
        exception = BadRequestException("Invalid request")
        
        # The exception should support message localization
        assert hasattr(exception, 'message')
        assert isinstance(exception.message, str)