"""FastAPI exception handlers for application exceptions.

This module provides exception handlers that convert application exceptions
into proper HTTP responses with consistent error formatting.
"""

from typing import Any

from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from pattern_stack.atoms.exceptions import (
    BaseAppError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    PermissionError,
    ValidationError,
)


async def base_app_error_handler(request: Request, exc: BaseAppError) -> JSONResponse:
    """Handle BaseAppError and its subclasses.

    Converts application exceptions into JSON responses with proper status codes.
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.error_code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """Handle Starlette/FastAPI HTTP exceptions.

    Provides consistent error format for built-in HTTP exceptions.
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": exc.detail,
                "details": None,
            }
        },
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle FastAPI request validation errors.

    Converts Pydantic validation errors into our standard error format.
    """
    # Extract field errors from Pydantic validation errors
    field_errors: dict[str, list[str]] = {}
    for error in exc.errors():
        # Get the field path (e.g., ['body', 'field_name'])
        loc = error["loc"]
        # Skip 'body' prefix for request body fields
        field_path = ".".join(str(x) for x in loc[1:] if x != "body")
        if not field_path and len(loc) > 0:
            field_path = str(loc[-1])

        # Add error message to field
        if field_path not in field_errors:
            field_errors[field_path] = []
        field_errors[field_path].append(error["msg"])

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Request validation failed",
                "details": {
                    "field_errors": field_errors,
                },
            }
        },
    )


def register_exception_handlers(app: Any) -> None:
    """Register all exception handlers with the FastAPI app.

    Args:
        app: FastAPI application instance
    """
    # Register handlers for custom exceptions
    app.add_exception_handler(BaseAppError, base_app_error_handler)
    app.add_exception_handler(NotFoundError, base_app_error_handler)
    app.add_exception_handler(PermissionError, base_app_error_handler)
    app.add_exception_handler(ValidationError, base_app_error_handler)
    app.add_exception_handler(BusinessRuleError, base_app_error_handler)
    app.add_exception_handler(ConflictError, base_app_error_handler)

    # Register handlers for built-in exceptions
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
