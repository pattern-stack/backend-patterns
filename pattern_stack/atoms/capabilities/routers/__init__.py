"""Router factories for capabilities.

This module provides router factory functions for capabilities that expose
API endpoints.
"""

from pattern_stack.atoms.capabilities.routers.history import create_history_router

__all__ = [
    "create_history_router",
]
