"""Application factory for Pattern Stack framework.

This module provides a pre-configured FastAPI application factory with:
- CORS middleware
- Request logging with request ID tracking
- Exception handlers for common errors
- Health and readiness endpoints
- Settings injection

Public API:
- create_app(): Create FastAPI application with standard configuration
- create_pattern_stack_app(): Convenience wrapper with auto-configuration
- lifespan: Application lifecycle context manager
"""

from pattern_stack.atoms.app.factory import create_app
from pattern_stack.atoms.app.helpers import create_pattern_stack_app
from pattern_stack.atoms.app.lifecycle import lifespan

__all__ = [
    "create_app",
    "create_pattern_stack_app",
    "lifespan",
]
