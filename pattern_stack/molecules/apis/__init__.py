"""API facade base classes for permission-aware entity interfaces.

This module provides base classes for building API facades that handle
authorization and response shaping based on viewer permissions.
"""

from pattern_stack.molecules.apis.base import EntityAPIBase, SchemaBasedAPIBase

__all__ = [
    "EntityAPIBase",
    "SchemaBasedAPIBase",
]
