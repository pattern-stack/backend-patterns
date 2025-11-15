"""FastAPI integration helper for Pattern Stack.

This module provides a convenience factory function for creating FastAPI
applications with intelligent event system auto-configuration.
"""

import os
from typing import Any, Literal

from fastapi import FastAPI

from pattern_stack.atoms.app import create_app
from pattern_stack.atoms.config.settings import Settings
from pattern_stack.atoms.shared.events import EventStoreConfig, reset_event_store


def create_pattern_stack_app(
    title: str | None = None,
    version: str | None = None,
    event_store: Literal["auto", "database", "memory", "none"] = "auto",
    database_url: str | None = None,
    enable_cors: bool = False,
    cors_origins: str | list[str] | None = None,
    **kwargs: Any,
) -> FastAPI:
    """Create a Pattern Stack FastAPI application with auto-configuration.

    This is a convenience wrapper around create_app() that provides:
    - Intelligent event system backend selection
    - Simplified CORS configuration
    - Database URL override capability
    - Settings customization through kwargs

    Args:
        title: Application title (defaults to settings.APP_NAME)
        version: Application version (defaults to settings.APP_VERSION)
        event_store: Event backend mode:
            - "auto": Use database if DATABASE_URL exists, else memory
            - "database": Require DATABASE_URL, use DatabaseEventStore
            - "memory": Use MemoryEventStore (non-persistent)
            - "none": Skip event system initialization
        database_url: Database connection URL (overrides settings.DATABASE_URL)
        enable_cors: Whether to enable CORS middleware
        cors_origins: CORS allowed origins (string or list)
        **kwargs: Additional settings to override (debug, log_level, etc.)

    Returns:
        Configured FastAPI application instance

    Raises:
        ValueError: If event_store is invalid or required DATABASE_URL is missing

    Examples:
        >>> # Auto-configure based on environment
        >>> app = create_pattern_stack_app(
        ...     title="My App",
        ...     version="1.0.0"
        ... )

        >>> # Force memory backend for development
        >>> app = create_pattern_stack_app(
        ...     title="Dev App",
        ...     event_store="memory",
        ...     enable_cors=True,
        ...     cors_origins=["http://localhost:3000"]
        ... )

        >>> # Production with database backend
        >>> app = create_pattern_stack_app(
        ...     title="Prod App",
        ...     event_store="database",
        ...     database_url=os.getenv("DATABASE_URL"),
        ...     enable_cors=True
        ... )
    """
    # Validate event_store parameter
    valid_modes = ["auto", "database", "memory", "none"]
    if event_store not in valid_modes:
        raise ValueError(
            f"event_store must be one of: {', '.join(repr(m) for m in valid_modes)}"
        )

    # Prepare settings overrides
    # Convert kwargs keys to uppercase to match Settings field names
    settings_overrides = {k.upper(): v for k, v in kwargs.items()}

    # Override title and version if provided
    if title is not None:
        settings_overrides["APP_NAME"] = title
    if version is not None:
        settings_overrides["APP_VERSION"] = version

    # Override database URL if provided
    if database_url is not None:
        settings_overrides["DATABASE_URL"] = database_url

    # Configure CORS settings if enabled
    if enable_cors and cors_origins is not None:
        if isinstance(cors_origins, list):
            settings_overrides["CORS_ALLOW_ORIGINS"] = ",".join(cors_origins)
        else:
            settings_overrides["CORS_ALLOW_ORIGINS"] = cors_origins

    # Configure event store backend based on event_store mode
    # We use EventStoreConfig to directly configure the global event store
    # This bypasses the settings cache and ensures the correct backend is used
    if event_store == "auto":
        # Auto mode: use database if URL is explicitly provided or in environment
        # Otherwise, default to memory backend for safety
        auto_db_url = database_url or os.getenv("DATABASE_URL")

        if auto_db_url and not auto_db_url.startswith("sqlite"):
            # Configure database event store with explicitly provided URL
            EventStoreConfig.configure_for_production(database_url=auto_db_url)
        else:
            # Configure memory event store (safe default)
            EventStoreConfig.configure_for_testing()

    elif event_store == "database":
        # Database mode: require DATABASE_URL
        database_db_url: str | None = database_url or os.getenv("DATABASE_URL")
        if not database_db_url:
            raise ValueError(
                "DATABASE_URL is required when event_store='database'. "
                "Either pass database_url parameter or set DATABASE_URL environment variable."
            )
        # database_db_url is guaranteed to be str here due to the check above
        settings_overrides["DATABASE_URL"] = database_db_url
        # Configure database event store
        EventStoreConfig.configure_for_production(database_url=database_db_url)

    elif event_store == "memory":
        # Memory mode: use MemoryEventStore
        EventStoreConfig.configure_for_testing()

    elif event_store == "none":
        # None mode: reset event store (it will be lazily initialized if needed)
        # For now, we use memory as a safe default
        EventStoreConfig.configure_for_testing()

    # Create settings instance with overrides
    # We need to pass the overrides to Settings constructor
    settings = Settings(**settings_overrides)

    # Create and return the FastAPI app using the standard factory
    return create_app(settings)
