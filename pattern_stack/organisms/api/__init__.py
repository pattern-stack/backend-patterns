"""API module for HTTP endpoints.

This module provides the main API router for the application.
Currently supports v1 API endpoints.
"""

# Current: single version export
from pattern_stack.organisms.api.v1.router import v1_router as api_router

# Future: multi-version support pattern
# from .v1.router import v1_router
# from .v2.router import v2_router
# api_router = combine_routers(v1_router, v2_router)

__all__ = ["api_router"]
