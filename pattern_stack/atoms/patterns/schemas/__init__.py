"""Typed schemas for Pattern Stack JSON fields.

This module provides typed Pydantic schemas to replace untyped JSON dictionary
fields in patterns, enabling:
- Type safety with IDE autocomplete
- Immediate validation on assignment
- Structured data management
- Clear documentation of field requirements
"""

from pattern_stack.atoms.patterns.schemas.base import TypedJSONSchema
from pattern_stack.atoms.patterns.schemas.common import Address, NotificationPreferences
from pattern_stack.atoms.patterns.schemas.profiles import (
    PROFILE_TYPES,
    BasicProfile,
    ContactProfile,
    OrganizationProfile,
    UserProfile,
)
from pattern_stack.atoms.patterns.schemas.ui import UISchemaBase

__all__ = [
    "PROFILE_TYPES",
    # Common schemas
    "Address",
    # Profile schemas
    "BasicProfile",
    "ContactProfile",
    "NotificationPreferences",
    "OrganizationProfile",
    # Base classes
    "TypedJSONSchema",
    "UISchemaBase",
    "UserProfile",
]
