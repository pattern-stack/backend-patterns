"""Custom OpenAPI schema generation with sync and RBAC extensions.

This module provides custom OpenAPI schema generation that injects
sync-patterns metadata (x-sync, x-rbac, x-sync-exclude, x-owner-only)
based on Pattern configuration and Field metadata.
"""

from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


def get_sync_openapi_schema(app: FastAPI) -> dict[str, Any]:
    """Generate OpenAPI schema with x-sync and x-rbac extensions.

    Injects custom extensions into the OpenAPI schema based on
    Pattern configuration and Field metadata.

    Args:
        app: FastAPI application instance

    Returns:
        OpenAPI schema dictionary with sync extensions
    """
    if app.openapi_schema:
        return app.openapi_schema

    # Generate base schema
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    # Inject x-sync into paths based on registered patterns
    _inject_path_extensions(openapi_schema)

    # Inject x-sync-exclude and x-owner-only into schema properties
    _inject_schema_extensions(openapi_schema)

    app.openapi_schema = openapi_schema
    return app.openapi_schema


def _inject_path_extensions(schema: dict[str, Any]) -> None:
    """Inject x-sync and x-rbac extensions into path items.

    Args:
        schema: OpenAPI schema dictionary to modify in place
    """
    paths = schema.get("paths", {})

    for path, path_item in paths.items():
        # Determine model class from path (convention-based)
        model_class = _get_model_for_path(path)
        if not model_class:
            continue

        pattern_config = getattr(model_class, "Pattern", None)
        if not pattern_config:
            continue

        # Inject x-sync with mode
        # Priority: sync_mode > local_first (deprecated) > default "api"
        sync_mode = getattr(pattern_config, "sync_mode", None)
        if sync_mode is None:
            # Backward compat: local_first=True maps to "local_first" mode
            local_first = getattr(pattern_config, "local_first", False)
            sync_mode = "local_first" if local_first else "api"

        path_item["x-sync"] = {
            "mode": sync_mode,
        }

        # Inject x-rbac if configured
        field_groups = getattr(pattern_config, "field_groups", None)
        role_permissions = getattr(pattern_config, "role_permissions", None)

        if field_groups or role_permissions:
            path_item["x-rbac"] = {}
            if field_groups:
                path_item["x-rbac"]["field_groups"] = field_groups
            if role_permissions:
                path_item["x-rbac"]["role_permissions"] = role_permissions


def _inject_schema_extensions(schema: dict[str, Any]) -> None:
    """Inject x-sync-exclude and x-owner-only into schema properties.

    Args:
        schema: OpenAPI schema dictionary to modify in place
    """
    components = schema.get("components", {})
    schemas = components.get("schemas", {})

    for schema_name, schema_def in schemas.items():
        model_class = _get_model_for_schema(schema_name)
        if not model_class or not hasattr(model_class, "__table__"):
            continue

        properties = schema_def.get("properties", {})

        for column in model_class.__table__.columns:
            if column.name not in properties:
                continue

            col_info = column.info or {}

            # Inject x-sync-exclude
            sync_info = col_info.get("sync", {})
            if sync_info.get("exclude"):
                properties[column.name]["x-sync-exclude"] = True

            # Inject x-owner-only
            rbac_info = col_info.get("rbac", {})
            if rbac_info.get("owner_only"):
                properties[column.name]["x-owner-only"] = True


def _get_model_for_path(path: str) -> type[BasePattern] | None:
    """Get model class for a path using pattern registry.

    Uses convention: /contacts -> Contact, /accounts -> Account

    Args:
        path: API path string (e.g., "/api/contacts/{id}")

    Returns:
        Model class if found, None otherwise
    """
    # Extract resource name from path (e.g., "/api/contacts/{id}" -> "contacts")
    parts = path.strip("/").split("/")
    for part in parts:
        if part and not part.startswith("{"):
            # Try to find matching pattern
            resource = part.rstrip("s")  # contacts -> contact
            for _name, cls in BasePattern._registry.items():
                pattern_config = getattr(cls, "Pattern", None)
                if pattern_config:
                    entity = getattr(pattern_config, "entity", "").lower()
                    if entity == resource:
                        return cls
    return None


def _get_model_for_schema(schema_name: str) -> type[BasePattern] | None:
    """Get model class for a schema name.

    Uses pattern registry to match schema names to models.

    Args:
        schema_name: Schema name from OpenAPI components

    Returns:
        Model class if found, None otherwise
    """
    # Try direct match first
    if schema_name in BasePattern._registry:
        return BasePattern._registry[schema_name]

    # Try case-insensitive match
    for name, cls in BasePattern._registry.items():
        if name.lower() == schema_name.lower():
            return cls

    return None
