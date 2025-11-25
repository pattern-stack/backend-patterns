"""Router factories for Pattern Stack API endpoints.

This module provides reusable router factory functions that create
pre-configured FastAPI routers for common entity operations.
"""

from pattern_stack.atoms.api.routers.fields import DbDependency, create_field_router

__all__ = ["DbDependency", "create_field_router"]
