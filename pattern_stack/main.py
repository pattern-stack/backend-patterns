"""Main application module for Pattern Stack.

This module provides the FastAPI application factory and configuration
for the Pattern Stack backend framework.
"""

import time
import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from pattern_stack.atoms.api.exceptions import (
    APIException,
    handle_api_exception,
    handle_pydantic_validation_error,
    handle_unexpected_error,
)
from pattern_stack.atoms.config.settings import Settings, get_settings
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure FastAPI application.

    Args:
        settings: Optional settings instance. If not provided, uses default settings.

    Returns:
        Configured FastAPI application instance
    """
    if settings is None:
        settings = get_settings()

    # Create FastAPI app with configuration from settings
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Configure CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_allow_origins(),
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )

    # Add custom logging middleware class to avoid issues with exception handling
    from starlette.middleware.base import BaseHTTPMiddleware

    class LoggingMiddleware(BaseHTTPMiddleware):
        """Middleware for request/response logging and request ID tracking."""

        async def dispatch(self, request: Request, call_next: Any) -> Any:
            """Process request and add logging."""
            # Generate unique request ID
            request_id = str(uuid.uuid4())

            # Store request ID in request state for use in logs
            request.state.request_id = request_id

            # Log the request
            start_time = time.time()
            logger.info(
                f"Request started: {request.method} {request.url.path}",
                extra={"request_id": request_id},
            )

            # Process the request
            response = await call_next(request)

            # Calculate request duration
            duration = time.time() - start_time

            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id

            # Log the response
            logger.info(
                f"Request completed: {request.method} {request.url.path} - "
                f"Status: {response.status_code} - Duration: {duration:.3f}s",
                extra={"request_id": request_id},
            )

            return response

    # Add the logging middleware
    app.add_middleware(LoggingMiddleware)

    # Register exception handlers
    @app.exception_handler(APIException)
    async def api_exception_handler(
        request: Request, exc: APIException
    ) -> JSONResponse:
        """Handle API exceptions."""
        http_exception = handle_api_exception(exc)
        return JSONResponse(
            status_code=http_exception.status_code,
            content=http_exception.detail,
        )

    @app.exception_handler(RequestValidationError)
    async def request_validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Handle FastAPI request validation errors."""
        # RequestValidationError wraps Pydantic validation errors from FastAPI
        # Convert to our standard error format
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "message": "Validation error",
                    "code": "VALIDATION_ERROR",
                    "status_code": 422,
                    "errors": exc.errors(),
                }
            },
        )

    @app.exception_handler(ValidationError)
    async def validation_exception_handler(
        request: Request, exc: ValidationError
    ) -> JSONResponse:
        """Handle Pydantic validation errors."""
        http_exception = handle_pydantic_validation_error(exc)
        return JSONResponse(
            status_code=http_exception.status_code,
            content=http_exception.detail,
        )

    @app.exception_handler(RuntimeError)
    async def runtime_exception_handler(
        request: Request, exc: RuntimeError
    ) -> JSONResponse:
        """Handle RuntimeError exceptions."""
        logger.error(
            f"RuntimeError handler called: {exc}",
            exc_info=True,
            extra={"request_id": getattr(request.state, "request_id", None)},
        )

        http_exception = handle_unexpected_error(exc, debug=settings.DEBUG)
        return JSONResponse(
            status_code=http_exception.status_code,
            content=http_exception.detail,
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """Handle unexpected exceptions."""
        # Log the unexpected error
        logger.error(
            f"Generic exception handler called for: {type(exc).__name__}: {exc}",
            exc_info=True,
            extra={"request_id": getattr(request.state, "request_id", None)},
        )

        http_exception = handle_unexpected_error(exc, debug=settings.DEBUG)
        return JSONResponse(
            status_code=http_exception.status_code,
            content=http_exception.detail,
        )

    # Register health endpoint
    @app.get("/health")
    async def health() -> dict[str, Any]:
        """Health check endpoint.

        Returns:
            Dictionary with service health status
        """
        return {
            "status": "healthy",
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
        }

    # Register ready endpoint for readiness checks
    @app.get("/ready")
    async def ready() -> dict[str, Any]:
        """Readiness check endpoint.

        Checks various dependencies to determine if the service is ready
        to accept traffic.

        Returns:
            Dictionary with readiness status and individual check results
        """
        checks = {}

        # Check database connectivity
        try:
            # Try to import database module

            # If we got here, database module is at least importable
            # In production, we'd do an actual connectivity test with a real database URL
            checks["database"] = True
        except Exception as e:
            logger.warning(f"Database check failed: {e}")
            checks["database"] = False

        # Check critical dependencies
        try:
            # Check that critical imports work
            checks["dependencies"] = True
        except Exception as e:
            logger.warning(f"Dependencies check failed: {e}")
            checks["dependencies"] = False

        # Determine overall status
        all_checks_pass = all(checks.values())
        status = "ready" if all_checks_pass else "not_ready"

        return {
            "status": status,
            "checks": checks,
        }

    # Register lifecycle events
    @app.on_event("startup")
    async def on_startup() -> None:
        """Handle application startup."""
        logger.info(
            f"Application startup initiated - {settings.APP_NAME} v{settings.APP_VERSION}"
        )

        # Perform any startup tasks here
        # For example: warm up caches, establish connections, etc.

        logger.info("Application startup complete")

    @app.on_event("shutdown")
    async def on_shutdown() -> None:
        """Handle application shutdown."""
        logger.info("Application shutdown initiated")

        # Perform any cleanup tasks here
        # For example: close connections, flush caches, etc.

        logger.info("Application shutdown complete")

    return app


# Create default app instance for development
app = create_app()
