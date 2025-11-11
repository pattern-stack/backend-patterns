"""FastAPI dependency injection utilities.

This module provides dependency injection helpers for FastAPI route handlers,
including API facades and other dependencies.
"""

from pattern_stack.organisms.api.dependencies.apis import create_api_dependency

__all__ = [
    "create_api_dependency",
]
