"""Blessed users feature for Pattern Stack.

Provides a production-ready User model and UserService following
Pattern Stack architecture. This feature handles user data management
(CRUD operations) only - authentication logic belongs in the auth feature.
"""

from pattern_stack.features.users.models import User
from pattern_stack.features.users.schemas import (
    UserCreate,
    UserResponse,
    UserUpdate,
)
from pattern_stack.features.users.service import UserService

__all__ = [
    "User",
    "UserCreate",
    "UserResponse",
    "UserService",
    "UserUpdate",
]
