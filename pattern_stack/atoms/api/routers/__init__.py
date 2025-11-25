"""Router factories for Pattern Stack API endpoints.

This module provides reusable router factory functions that create
pre-configured FastAPI routers for common entity operations.
"""

from pattern_stack.atoms.api.routers.fields import create_field_router

__all__ = ["create_field_router"]
