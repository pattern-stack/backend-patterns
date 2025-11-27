"""Model discovery utilities for automatic router registration.

This module provides utilities to discover Pattern Stack models that use
ExtensibleFieldsMixin and automatically generate field management routers.

Example:
    >>> from pattern_stack.atoms.app.discovery import (
    ...     discover_extensible_models,
    ...     create_field_routers_for_models,
    ... )
    >>> from my_app.database import Base
    >>>
    >>> # Discover models with ExtensibleFieldsMixin
    >>> models = discover_extensible_models(Base)
    >>> print([m.__name__ for m in models])  # ['Account', 'Contact', ...]
    >>>
    >>> # Create routers for discovered models
    >>> routers = create_field_routers_for_models(models)
    >>> for router in routers:
    ...     app.include_router(router)
"""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator, Callable
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from fastapi import APIRouter
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import DeclarativeBase

# Type alias for database dependency
DbDependency = Callable[[], AsyncGenerator["AsyncSession", None]]

logger = logging.getLogger(__name__)


def discover_extensible_models(
    base_class: type[DeclarativeBase],
) -> list[type]:
    """Discover all models that use ExtensibleFieldsMixin.

    Iterates through the SQLAlchemy model registry and finds models that:
    1. Have ExtensibleFieldsMixin in their inheritance chain
    2. Have a Pattern class with an 'entity' attribute

    Args:
        base_class: SQLAlchemy declarative base class (e.g., Base)

    Returns:
        List of model classes that have ExtensibleFieldsMixin and Pattern.entity

    Example:
        >>> from my_app.database import Base
        >>> models = discover_extensible_models(Base)
        >>> for model in models:
        ...     print(f"{model.__name__}: {model.Pattern.entity}")
    """
    # Import here to avoid circular imports
    from pattern_stack.atoms.fields.mixins import ExtensibleFieldsMixin
    from pattern_stack.atoms.patterns.base import BasePattern

    extensible_models: list[type[BasePattern]] = []

    # Check if base_class has a registry attribute
    if not hasattr(base_class, "registry"):
        logger.warning(
            "Base class %s does not have a registry attribute. Cannot discover models.",
            base_class.__name__,
        )
        return extensible_models

    for mapper in base_class.registry.mappers:
        model_class = mapper.class_

        # Skip if not a subclass of both ExtensibleFieldsMixin AND BasePattern
        # ExtensibleFieldsMixin provides the custom fields functionality
        # BasePattern provides the Pattern configuration class
        if not issubclass(model_class, ExtensibleFieldsMixin):
            continue
        if not issubclass(model_class, BasePattern):
            logger.debug(
                "Model %s has ExtensibleFieldsMixin but not BasePattern, skipping",
                model_class.__name__,
            )
            continue

        # At this point mypy knows model_class is type[BasePattern]
        # and BasePattern has Pattern class with entity attribute
        if not hasattr(model_class.Pattern, "entity"):
            logger.debug(
                "Model %s has Pattern class but no 'entity' attribute, skipping",
                model_class.__name__,
            )
            continue

        extensible_models.append(model_class)
        logger.debug(
            "Discovered extensible model: %s (entity=%s)",
            model_class.__name__,
            model_class.Pattern.entity,
        )

    logger.info(
        "Discovered %d models with ExtensibleFieldsMixin", len(extensible_models)
    )
    logger.debug("Extensible models: %s", [m.__name__ for m in extensible_models])

    return extensible_models


def create_field_routers_for_models(
    models: list[Any],
    api_prefix: str = "/api/v1",
    db_dependency: DbDependency | None = None,
) -> list[APIRouter]:
    """Create field routers for a list of models.

    For each model, creates a field router using:
    - entity_type: from model.Pattern.entity
    - prefix: {api_prefix}/{model.__tablename__}/fields
    - tags: based on entity name
    - model_class: the model class for static field introspection

    Args:
        models: List of model classes with ExtensibleFieldsMixin
        api_prefix: API prefix for routes (default: "/api/v1")
        db_dependency: Optional custom database dependency

    Returns:
        List of configured APIRouter instances

    Example:
        >>> models = discover_extensible_models(Base)
        >>> routers = create_field_routers_for_models(
        ...     models,
        ...     api_prefix="/api/v1",
        ...     db_dependency=my_get_db,
        ... )
        >>> for router in routers:
        ...     app.include_router(router)
    """
    # Import here to avoid circular imports
    from pattern_stack.atoms.api.routers.fields import create_field_router

    routers: list[APIRouter] = []

    for model_class in models:
        entity = model_class.Pattern.entity
        tablename = model_class.__tablename__

        # Create tag from entity name (e.g., "account" -> "Account Fields")
        tag = f"{entity.replace('_', ' ').title()} Fields"

        router = create_field_router(
            entity_type=entity,
            prefix=f"{api_prefix}/{tablename}/fields",
            tags=[tag],
            db_dependency=db_dependency,
            model_class=model_class,
        )
        routers.append(router)

        logger.debug(
            "Created field router for %s at %s/%s/fields",
            model_class.__name__,
            api_prefix,
            tablename,
        )

    logger.info("Created %d field routers", len(routers))
    logger.debug("Field routers created for models: %s", [m.__name__ for m in models])

    return routers
