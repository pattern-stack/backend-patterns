"""Router factories for capabilities.

This module provides router factory functions for capabilities that expose
API endpoints.
"""

from pattern_stack.atoms.capabilities.routers.history import create_history_router
from pattern_stack.atoms.capabilities.routers.sync import (
    create_integration_router,  # Backward compatibility alias
    create_sync_router,
)

__all__ = [
    "create_history_router",
    "create_integration_router",  # Deprecated, use create_sync_router
    "create_sync_router",
]
