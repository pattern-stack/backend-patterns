"""API facade base classes for permission-aware entity interfaces.

This module provides base classes for building API facades that handle
authorization and response shaping based on viewer permissions.
"""

from pattern_stack.molecules.apis.auth import AuthAPI
from pattern_stack.molecules.apis.base import EntityAPIBase, SchemaBasedAPIBase
from pattern_stack.molecules.apis.metadata_api_base import MetadataAPIBase

__all__ = [
    "AuthAPI",
    "EntityAPIBase",
    "MetadataAPIBase",
    "SchemaBasedAPIBase",
]
