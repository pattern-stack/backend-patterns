"""Main application module for Pattern Stack.

This module provides the FastAPI application factory and configuration
for the Pattern Stack backend framework.
"""

import asyncio
import importlib.util
import time
import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy import text

from pattern_stack.atoms.api.exceptions import (
    APIException,
    handle_api_exception,
    handle_pydantic_validation_error,
    handle_unexpected_error,
)
from pattern_stack.atoms.config.settings import Settings, get_settings
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application lifecycle with startup and shutdown events.

    This context manager handles application initialization and cleanup,
    replacing the deprecated @app.on_event decorators.
    """
    # Get settings from app state
    settings = app.state.settings

    # Startup
    logger.info(
        f"Application startup initiated - {settings.APP_NAME} v{settings.APP_VERSION}"
    )

    # Cache module availability check at startup for performance
    modules_to_check = [
        "pattern_stack.atoms",
        "pattern_stack.atoms.api",
        "pattern_stack.atoms.config",
        "pattern_stack.atoms.data",
        "pattern_stack.atoms.security",
        "pattern_stack.atoms.validators",
        "pattern_stack.features",
        "pattern_stack.molecules",
        "pattern_stack.organisms",
    ]

    try:
        for module_name in modules_to_check:
            spec = importlib.util.find_spec(module_name)
            if spec is None:
                raise ImportError(f"Module {module_name} not found")
        app.state.modules_available = True
        logger.info("All Pattern Stack modules verified")
    except ImportError as e:
        logger.warning(f"Module verification failed during startup: {e}")
        app.state.modules_available = False

    logger.info("Application startup complete")

    # Yield control to the application
    yield

    # Shutdown
    logger.info("Application shutdown initiated")

    # Perform any cleanup tasks here
    # For example: close connections, flush caches, etc.

    logger.info("Application shutdown complete")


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
        lifespan=lifespan,
    )

    # Store settings in app state for access in lifespan and endpoints
    app.state.settings = settings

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
    @app.get("/ready", response_model=None)
    async def ready() -> dict[str, Any] | JSONResponse:
        """Readiness check endpoint.

        Checks database connectivity, Pattern Stack module availability,
        and optional cache connectivity to determine if the service is ready
        to accept traffic.

        Returns:
            Dictionary with readiness status and individual check results:
            - database: Database connectivity status
            - dependencies: Pattern Stack modules availability
            - cache: Cache connectivity status (optional, None if not configured)

        Response codes:
            200: All required checks pass, service is ready
            503: One or more required checks failed, service is not ready
        """
        checks: dict[str, bool | None] = {}

        # Check database connectivity with timeout protection
        try:
            # Import database manager for lightweight connectivity check
            from pattern_stack.atoms.config.settings import get_settings
            from pattern_stack.atoms.data.database import get_database_manager

            # Get database URL from settings
            db_settings = get_settings()
            database_url = db_settings.DATABASE_URL

            # Get database manager and engine for lightweight check
            manager = get_database_manager(database_url)
            engine = await manager.get_engine()

            # Execute a simple query with timeout to test connectivity
            async with engine.connect() as conn:
                result = await asyncio.wait_for(
                    conn.scalar(text("SELECT 1")),
                    timeout=5.0,  # 5 second timeout
                )
                checks["database"] = result == 1
        except TimeoutError:
            logger.warning("Database health check timed out after 5 seconds")
            checks["database"] = False
        except ImportError as e:
            logger.warning(f"Database module import failed: {e}")
            checks["database"] = False
        except ValueError as e:
            # This happens when DATABASE_URL is not set
            if "DATABASE_URL" in str(e):
                logger.warning("Database not configured: DATABASE_URL not set")
            else:
                logger.warning(f"Database configuration error: {e}")
            checks["database"] = False
        except Exception as e:
            logger.warning(f"Database connectivity check failed: {e}")
            checks["database"] = False

        # Check critical dependencies (cached at startup for performance)
        checks["dependencies"] = getattr(app.state, "modules_available", False)

        # Check cache if available (optional)
        try:
            from pattern_stack.atoms.cache import get_cache

            cache = get_cache()
            # Use unique key with timestamp to prevent conflicts
            check_key = f"health_check_{int(time.time() * 1000000)}"
            await cache.set(check_key, "ok", expire=1)
            value = await cache.get(check_key)
            checks["cache"] = value == "ok"
        except ImportError:
            # Cache module not available, this is optional
            checks["cache"] = None
        except Exception as e:
            logger.warning(f"Cache check failed: {e}")
            checks["cache"] = False

        # Determine overall status
        # Only consider non-None checks (None means optional and not configured)
        required_checks = {k: v for k, v in checks.items() if v is not None}
        all_checks_pass = all(required_checks.values()) if required_checks else False
        status = "ready" if all_checks_pass else "not_ready"

        response_data = {
            "status": status,
            "checks": checks,
        }

        # Return 503 if not ready
        if status == "not_ready":
            return JSONResponse(status_code=503, content=response_data)

        # Future: Add metrics/monitoring hooks for health check results here
        # Example: metrics.record_health_check(checks)

        return response_data

    return app


# Create default app instance for development
app = create_app()
