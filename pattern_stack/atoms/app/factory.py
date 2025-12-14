"""FastAPI application factory for Pattern Stack."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Callable, Coroutine
from typing import TYPE_CHECKING, Any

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
from pattern_stack.atoms.app.lifecycle import lifespan
from pattern_stack.atoms.app.middleware import LoggingMiddleware
from pattern_stack.atoms.app.openapi import get_sync_openapi_schema
from pattern_stack.atoms.config.settings import Settings, get_settings
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import DeclarativeBase

# Type alias for database dependency
DbDependency = Callable[[], AsyncGenerator["AsyncSession", None]]

# Type alias for auth dependency - returns a user-like object
AuthDependency = Callable[..., Coroutine[Any, Any, Any]]

logger = get_logger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    auto_register_auth_router: bool = False,
    auth_router_prefix: str = "/auth",
    auth_router_db_dependency: DbDependency | None = None,
    auto_register_field_routers: bool = True,
    field_router_prefix: str = "/api/v1",
    field_router_db_dependency: DbDependency | None = None,
    field_router_auth_dependency: AuthDependency | None = None,
    base_class: type[DeclarativeBase] | None = None,
) -> FastAPI:
    """Create and configure FastAPI application.

    Args:
        settings: Optional settings instance. If not provided, uses default settings.
        auto_register_auth_router: Automatically register authentication router with
            login, register, refresh, and me endpoints (default: False).
        auth_router_prefix: URL prefix for auth endpoints (default: "/auth").
        auth_router_db_dependency: Optional custom db dependency for auth router.
            If not provided, uses pattern_stack.atoms.data.session.get_db.
        auto_register_field_routers: Automatically register field routers for models
            with ExtensibleFieldsMixin (default: True). Set to False to disable.
        field_router_prefix: API prefix for field routers (default: "/api/v1").
        field_router_db_dependency: Optional custom db dependency for field routers.
        field_router_auth_dependency: Optional auth dependency for field routers.
            When provided, the /metadata endpoint will resolve source_id (org_id)
            and user_id from the authenticated user's context automatically.
            The user object should have:
            - id: UUID (required) - used for user-specific fields
            - org_id: UUID (optional) - used for organization fields
        base_class: SQLAlchemy Base class for model discovery. If None, uses the
            framework's Base class from pattern_stack.atoms.data.database.

    Returns:
        Configured FastAPI application instance with:
        - CORS middleware
        - Request logging middleware
        - Exception handlers
        - Health and readiness endpoints
        - Auto-registered auth router (if enabled)
        - Auto-registered field routers (unless disabled)

    Example:
        >>> from pattern_stack.atoms.app import create_app
        >>>
        >>> # Zero-config - auto-registers field routers for ExtensibleFieldsMixin models
        >>> app = create_app()
        >>>
        >>> # Enable auth router with default /auth prefix
        >>> app = create_app(auto_register_auth_router=True)
        >>>
        >>> # Auth router with custom prefix
        >>> app = create_app(auto_register_auth_router=True, auth_router_prefix="/api/auth")
        >>>
        >>> # Custom field router prefix
        >>> app = create_app(field_router_prefix="/v2")
        >>>
        >>> # Explicit opt-out of field routers
        >>> app = create_app(auto_register_field_routers=False)
        >>>
        >>> # Custom Base class (advanced, for multi-database setups)
        >>> app = create_app(base_class=MyCustomBase)
        >>>
        >>> # With auth dependency for auth-aware metadata endpoint
        >>> from my_app.auth import get_current_user
        >>> app = create_app(field_router_auth_dependency=get_current_user)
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

    # Add logging middleware
    app.add_middleware(LoggingMiddleware)

    # Set up custom OpenAPI schema with sync extensions
    app.openapi = lambda: get_sync_openapi_schema(app)  # type: ignore[method-assign]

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
            import time

            from pattern_stack.atoms.cache import get_cache

            cache = get_cache()
            # Use unique key with timestamp to prevent conflicts
            check_key = f"health_check_{int(time.time() * 1000000)}"
            await cache.set(check_key, "ok", ttl=1)
            value = await cache.get(check_key)
            checks["cache"] = value == "ok"
        except ImportError:
            # Cache module not available, this is optional
            checks["cache"] = None
        except Exception as e:
            logger.warning(f"Cache check failed: {e}")
            checks["cache"] = False

        # Check event system if available (optional)
        try:
            from pattern_stack.atoms.shared.events.factory import get_event_store_health

            event_health = await get_event_store_health()
            checks["events"] = event_health["status"] == "healthy"
        except ImportError:
            # Event system not available, this is optional
            checks["events"] = None
        except Exception as e:
            logger.warning(f"Event system check failed: {e}")
            checks["events"] = False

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

    # Auth router registration
    if auto_register_auth_router:
        try:
            from pattern_stack.organisms.api.auth_router import create_auth_router

            # Use provided db dependency or default to pattern_stack's get_db
            auth_db_dep = auth_router_db_dependency
            if auth_db_dep is None:
                from pattern_stack.atoms.data.session import get_db

                auth_db_dep = get_db

            auth_router = create_auth_router(
                get_session=auth_db_dep,
                prefix=auth_router_prefix,
                tags=["auth"],
            )
            app.include_router(auth_router)

            logger.info(
                "Auto-registered auth router at %s (endpoints: login, register, refresh, me)",
                auth_router_prefix,
            )
        except ImportError as e:
            logger.warning(
                "Could not register auth router: %s. "
                "Ensure pattern_stack auth modules are available.",
                e,
            )

    # Field router discovery and registration
    # Wrapped in try-except since database module may not be configured
    try:
        from pattern_stack.atoms.app.discovery import discover_extensible_models

        # Use framework's Base if none provided
        discovery_base = base_class
        if discovery_base is None:
            from pattern_stack.atoms.data.database import Base

            discovery_base = Base

        models = discover_extensible_models(discovery_base)

        if auto_register_field_routers:
            if models:
                from pattern_stack.atoms.app.discovery import (
                    create_field_routers_for_models,
                )

                routers = create_field_routers_for_models(
                    models,
                    api_prefix=field_router_prefix,
                    db_dependency=field_router_db_dependency,
                    auth_dependency=field_router_auth_dependency,
                )

                for router in routers:
                    app.include_router(router)

                logger.info(
                    "Auto-registered %d field routers for models: %s (auth=%s)",
                    len(routers),
                    [m.__name__ for m in models],
                    "enabled" if field_router_auth_dependency else "disabled",
                )
            else:
                logger.debug(
                    "No models with ExtensibleFieldsMixin found for auto-registration"
                )
        elif models:
            # User explicitly opted out - log if they have extensible models
            # This helps users understand they have models that could use field routers
            logger.info(
                "Field router auto-registration disabled. "
                "Found %d models with ExtensibleFieldsMixin: %s. "
                "Remove auto_register_field_routers=False to enable.",
                len(models),
                [m.__name__ for m in models],
            )
    except ImportError:
        # Database module not available, skip field router registration
        pass

    return app
