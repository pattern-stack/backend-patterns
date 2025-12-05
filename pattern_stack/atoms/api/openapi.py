"""OpenAPI schema extensions for Pattern Stack.

This module provides utilities for extending OpenAPI schemas with custom metadata,
particularly for sync-patterns integration.
"""

from typing import Any


def get_sync_metadata(model_class: type) -> dict[str, Any] | None:
    """Extract sync metadata from a Pattern model for OpenAPI x-sync extension.

    Args:
        model_class: The model class (must have a Pattern inner class)

    Returns:
        Dictionary with sync metadata (sync_mode, sync_exclude) or None if no sync config

    sync_mode options:
        - "api": Server-first with TanStack Query (traditional REST, default)
        - "local_first": TanStack DB + Electric (sub-ms UI, in-memory sync)
        - "offline": RxDB + IndexedDB (survives refresh, works offline)

    Example:
        >>> class Contact(BasePattern):
        ...     class Pattern:
        ...         entity = "contact"
        ...         sync_mode = "offline"
        ...         sync_exclude = False
        ...
        >>> get_sync_metadata(Contact)
        {'sync_mode': 'offline', 'sync_exclude': False}
    """
    if not hasattr(model_class, "Pattern"):
        return None

    pattern_config = model_class.Pattern

    # Get sync configuration
    # Priority: sync_mode > local_first (deprecated) > default "api"
    sync_mode = getattr(pattern_config, "sync_mode", None)
    if sync_mode is None:
        # Backward compat: local_first=True maps to "local_first" mode
        local_first = getattr(pattern_config, "local_first", False)
        sync_mode = "local_first" if local_first else "api"

    sync_exclude = getattr(pattern_config, "sync_exclude", False)

    # Only return metadata if at least one non-default value is set
    # This keeps the OpenAPI spec clean for models without sync config
    if sync_mode != "api" or sync_exclude:
        return {
            "sync_mode": sync_mode,
            "sync_exclude": sync_exclude,
        }

    return None


def add_sync_extensions_to_schema(
    openapi_schema: dict[str, Any], app: Any
) -> dict[str, Any]:
    """Add x-sync extensions to OpenAPI schema paths.

    This function modifies the OpenAPI schema in-place to add x-sync extensions
    to entity endpoints based on their Pattern configuration.

    Args:
        openapi_schema: The OpenAPI schema dictionary
        app: The FastAPI application instance (used to discover routes and models)

    Returns:
        The modified OpenAPI schema (for chaining)

    Example:
        >>> from fastapi import FastAPI
        >>> app = FastAPI()
        >>> schema = app.openapi()
        >>> schema = add_sync_extensions_to_schema(schema, app)
    """
    # TODO: Implement when we have a way to map routes to models
    # This requires introspection of the FastAPI app's routes and their dependencies
    # For now, this is a placeholder that returns the schema unchanged
    #
    # Implementation plan:
    # 1. Iterate through app.routes
    # 2. For each route, identify the associated model (via dependency inspection)
    # 3. Get sync metadata from the model using get_sync_metadata()
    # 4. Add x-sync extension to the appropriate path operations in the schema
    #
    # Example structure:
    # {
    #   "paths": {
    #     "/contacts": {
    #       "x-sync": {
    #         "local_first": true,
    #         "sync_exclude": false
    #       },
    #       "get": {...},
    #       "post": {...}
    #     }
    #   }
    # }

    return openapi_schema


def customize_openapi_schema(app: Any) -> dict[str, Any]:
    """Generate customized OpenAPI schema with Pattern Stack extensions.

    This function should be assigned to app.openapi to override the default
    OpenAPI schema generation.

    Args:
        app: The FastAPI application instance

    Returns:
        OpenAPI schema with Pattern Stack extensions

    Example:
        >>> from fastapi import FastAPI
        >>> from pattern_stack.atoms.app import create_app
        >>> app = create_app()
        >>> app.openapi = lambda: customize_openapi_schema(app)
    """
    from fastapi.openapi.utils import get_openapi

    if app.openapi_schema:
        # Type assertion: openapi_schema is guaranteed to be dict[str, Any]
        return app.openapi_schema  # type: ignore[no-any-return]

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        openapi_version=app.openapi_version,
        description=app.description,
        routes=app.routes,
        servers=app.servers,
    )

    # Add sync extensions
    openapi_schema = add_sync_extensions_to_schema(openapi_schema, app)

    app.openapi_schema = openapi_schema
    # Type assertion: openapi_schema is guaranteed to be dict[str, Any]
    return app.openapi_schema  # type: ignore[no-any-return]
