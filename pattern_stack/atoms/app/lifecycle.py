"""Application lifecycle management for Pattern Stack."""

import importlib.util
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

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
    # CRITICAL: Only check atoms modules (framework code)
    modules_to_check = [
        "pattern_stack.atoms",
        "pattern_stack.atoms.api",
        "pattern_stack.atoms.config",
        "pattern_stack.atoms.data",
        "pattern_stack.atoms.security",
        "pattern_stack.atoms.validators",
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
