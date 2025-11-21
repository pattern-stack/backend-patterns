"""Organisms API layer.

This module contains FastAPI-related utilities and components for the organisms layer.
"""

from pattern_stack.organisms.api.metadata_router import create_metadata_router

__all__: list[str] = ["create_metadata_router"]
