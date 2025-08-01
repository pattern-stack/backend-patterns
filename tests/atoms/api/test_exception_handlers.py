"""Tests for FastAPI exception handlers."""

import json

import pytest
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from pattern_stack.atoms.api.exception_handlers import (
    base_app_error_handler,
    http_exception_handler,
    register_exception_handlers,
    validation_exception_handler,
)
from pattern_stack.atoms.exceptions import (
    BaseAppError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    PermissionError,
    ValidationError,
)


@pytest.fixture
def mock_request():
    """Create a mock request object."""
    return Request({"type": "http", "method": "GET", "url": {"path": "/test"}})


class TestBaseAppErrorHandler:
    """Test base_app_error_handler function."""

    @pytest.mark.asyncio
    async def test_base_app_error_handler_basic(self, mock_request):
        """Test handling of basic BaseAppError."""
        exc = BaseAppError("Test error message", "TEST_ERROR")
        response = await base_app_error_handler(mock_request, exc)

        assert response.status_code == 500
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["code"] == "TEST_ERROR"
        assert data["error"]["message"] == "Test error message"
        assert data["error"]["details"] is None

    @pytest.mark.asyncio
    async def test_base_app_error_handler_with_details(self, mock_request):
        """Test handling of BaseAppError with details."""
        exc = BaseAppError(
            "Test error message", "TEST_ERROR", details={"field": "value"}
        )
        response = await base_app_error_handler(mock_request, exc)

        assert response.status_code == 500
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["code"] == "TEST_ERROR"
        assert data["error"]["message"] == "Test error message"
        assert data["error"]["details"] == {"field": "value"}

    @pytest.mark.asyncio
    async def test_not_found_error_handler(self, mock_request):
        """Test handling of NotFoundError."""
        exc = NotFoundError("User not found", resource_type="User", resource_id="123")
        response = await base_app_error_handler(mock_request, exc)

        assert response.status_code == 404
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["code"] == "NOT_FOUND"
        assert data["error"]["message"] == "User not found"
        assert data["error"]["details"]["resource_type"] == "User"
        assert data["error"]["details"]["resource_id"] == "123"

    @pytest.mark.asyncio
    async def test_permission_error_handler(self, mock_request):
        """Test handling of PermissionError."""
        exc = PermissionError("Admin access required")
        response = await base_app_error_handler(mock_request, exc)

        assert response.status_code == 403
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["code"] == "PERMISSION_DENIED"
        assert data["error"]["message"] == "Admin access required"
        assert data["error"]["details"] is None

    @pytest.mark.asyncio
    async def test_validation_error_handler(self, mock_request):
        """Test handling of ValidationError."""
        exc = ValidationError(
            "Invalid input", field_errors={"field": ["error message"]}
        )
        response = await base_app_error_handler(mock_request, exc)

        assert response.status_code == 422  # ValidationError uses 422, not 400
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["code"] == "VALIDATION_ERROR"
        assert data["error"]["message"] == "Invalid input"
        assert data["error"]["details"]["field_errors"] == {"field": ["error message"]}

    @pytest.mark.asyncio
    async def test_business_rule_error_handler(self, mock_request):
        """Test handling of BusinessRuleError."""
        exc = BusinessRuleError(
            "Cannot process order", details={"reason": "insufficient funds"}
        )
        response = await base_app_error_handler(mock_request, exc)

        assert response.status_code == 400  # BusinessRuleError uses 400
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["code"] == "BUSINESS_RULE_ERROR"
        assert data["error"]["message"] == "Cannot process order"
        assert data["error"]["details"] == {"reason": "insufficient funds"}

    @pytest.mark.asyncio
    async def test_conflict_error_handler(self, mock_request):
        """Test handling of ConflictError."""
        exc = ConflictError("Duplicate entry", conflicting_field="email")
        response = await base_app_error_handler(mock_request, exc)

        assert response.status_code == 409
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["code"] == "CONFLICT"
        assert data["error"]["message"] == "Duplicate entry"
        assert data["error"]["details"]["conflicting_field"] == "email"


class TestHttpExceptionHandler:
    """Test http_exception_handler function."""

    @pytest.mark.asyncio
    async def test_http_404_exception(self, mock_request):
        """Test handling of 404 HTTP exception."""
        exc = StarletteHTTPException(status_code=404, detail="Resource not found")
        response = await http_exception_handler(mock_request, exc)

        assert response.status_code == 404
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["code"] == "HTTP_404"
        assert data["error"]["message"] == "Resource not found"
        assert data["error"]["details"] is None

    @pytest.mark.asyncio
    async def test_http_403_exception(self, mock_request):
        """Test handling of 403 HTTP exception."""
        exc = StarletteHTTPException(status_code=403, detail="Forbidden")
        response = await http_exception_handler(mock_request, exc)

        assert response.status_code == 403
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["code"] == "HTTP_403"
        assert data["error"]["message"] == "Forbidden"
        assert data["error"]["details"] is None

    @pytest.mark.asyncio
    async def test_http_500_exception(self, mock_request):
        """Test handling of 500 HTTP exception."""
        exc = StarletteHTTPException(status_code=500, detail="Internal server error")
        response = await http_exception_handler(mock_request, exc)

        assert response.status_code == 500
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["code"] == "HTTP_500"
        assert data["error"]["message"] == "Internal server error"
        assert data["error"]["details"] is None


class TestValidationExceptionHandler:
    """Test validation_exception_handler function."""

    @pytest.mark.asyncio
    async def test_simple_validation_error(self, mock_request):
        """Test handling of simple validation error."""
        # Create a mock validation error
        errors = [
            {
                "loc": ("body", "name"),
                "msg": "field required",
                "type": "value_error.missing",
            }
        ]
        exc = RequestValidationError(errors)
        response = await validation_exception_handler(mock_request, exc)

        assert response.status_code == 422
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["code"] == "VALIDATION_ERROR"
        assert data["error"]["message"] == "Request validation failed"
        assert data["error"]["details"]["field_errors"]["name"] == ["field required"]

    @pytest.mark.asyncio
    async def test_nested_validation_error(self, mock_request):
        """Test handling of nested field validation error."""
        errors = [
            {
                "loc": ("body", "user", "email"),
                "msg": "invalid email format",
                "type": "value_error.email",
            }
        ]
        exc = RequestValidationError(errors)
        response = await validation_exception_handler(mock_request, exc)

        assert response.status_code == 422
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["details"]["field_errors"]["user.email"] == [
            "invalid email format"
        ]

    @pytest.mark.asyncio
    async def test_multiple_field_errors(self, mock_request):
        """Test handling of multiple field errors."""
        errors = [
            {
                "loc": ("body", "name"),
                "msg": "field required",
                "type": "value_error.missing",
            },
            {
                "loc": ("body", "name"),
                "msg": "must be at least 3 characters",
                "type": "value_error.str.min_length",
            },
            {
                "loc": ("body", "age"),
                "msg": "must be greater than 0",
                "type": "value_error.number.not_gt",
            },
        ]
        exc = RequestValidationError(errors)
        response = await validation_exception_handler(mock_request, exc)

        assert response.status_code == 422
        body = response.body.decode()
        data = json.loads(body)
        # Check that name field has multiple errors
        assert data["error"]["details"]["field_errors"]["name"] == [
            "field required",
            "must be at least 3 characters",
        ]
        assert data["error"]["details"]["field_errors"]["age"] == [
            "must be greater than 0"
        ]

    @pytest.mark.asyncio
    async def test_query_param_validation_error(self, mock_request):
        """Test handling of query parameter validation error."""
        errors = [
            {
                "loc": ("query", "page"),
                "msg": "value is not a valid integer",
                "type": "type_error.integer",
            }
        ]
        exc = RequestValidationError(errors)
        response = await validation_exception_handler(mock_request, exc)

        assert response.status_code == 422
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["details"]["field_errors"]["page"] == [
            "value is not a valid integer"
        ]

    @pytest.mark.asyncio
    async def test_path_param_validation_error(self, mock_request):
        """Test handling of path parameter validation error."""
        errors = [
            {
                "loc": ("path", "user_id"),
                "msg": "value is not a valid uuid",
                "type": "type_error.uuid",
            }
        ]
        exc = RequestValidationError(errors)
        response = await validation_exception_handler(mock_request, exc)

        assert response.status_code == 422
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["details"]["field_errors"]["user_id"] == [
            "value is not a valid uuid"
        ]

    @pytest.mark.asyncio
    async def test_list_index_validation_error(self, mock_request):
        """Test handling of list index validation error."""
        errors = [
            {
                "loc": ("body", "items", 0, "price"),
                "msg": "must be greater than 0",
                "type": "value_error.number.not_gt",
            }
        ]
        exc = RequestValidationError(errors)
        response = await validation_exception_handler(mock_request, exc)

        assert response.status_code == 422
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["details"]["field_errors"]["items.0.price"] == [
            "must be greater than 0"
        ]

    @pytest.mark.asyncio
    async def test_root_validation_error(self, mock_request):
        """Test handling of root validation error."""
        errors = [
            {
                "loc": ("__root__",),
                "msg": "passwords do not match",
                "type": "value_error",
            }
        ]
        exc = RequestValidationError(errors)
        response = await validation_exception_handler(mock_request, exc)

        assert response.status_code == 422
        body = response.body.decode()
        data = json.loads(body)
        assert data["error"]["details"]["field_errors"]["__root__"] == [
            "passwords do not match"
        ]


class TestRegisterExceptionHandlers:
    """Test register_exception_handlers function."""

    def test_register_all_handlers(self):
        """Test that all exception handlers are registered."""
        app = FastAPI()

        # Initially, app should have no custom exception handlers
        initial_handlers = len(app.exception_handlers)

        # Register our handlers
        register_exception_handlers(app)

        # Check that handlers were added
        assert len(app.exception_handlers) > initial_handlers

        # Check specific handlers are registered
        assert BaseAppError in app.exception_handlers
        assert NotFoundError in app.exception_handlers
        assert PermissionError in app.exception_handlers
        assert ValidationError in app.exception_handlers
        assert BusinessRuleError in app.exception_handlers
        assert ConflictError in app.exception_handlers
        assert StarletteHTTPException in app.exception_handlers
        assert RequestValidationError in app.exception_handlers

    def test_handlers_are_correct_functions(self):
        """Test that the correct handler functions are registered."""
        app = FastAPI()
        register_exception_handlers(app)

        # Check that BaseAppError and its subclasses use the same handler
        assert app.exception_handlers[BaseAppError] == base_app_error_handler
        assert app.exception_handlers[NotFoundError] == base_app_error_handler
        assert app.exception_handlers[PermissionError] == base_app_error_handler

        # Check built-in exception handlers
        assert app.exception_handlers[StarletteHTTPException] == http_exception_handler
        assert (
            app.exception_handlers[RequestValidationError]
            == validation_exception_handler
        )
