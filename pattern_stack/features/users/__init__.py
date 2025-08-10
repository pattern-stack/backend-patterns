"""Users feature - Lean user management for Pattern Stack.

This feature provides core user management functionality including:
- User model with identity, security, and preference fields
- CRUD operations and essential business logic
- Password management and email verification
- Account locking/unlocking

Following Atomic Architecture v2.1 principles.
"""

from pattern_stack.features.users.models import User
from pattern_stack.features.users.schemas import (
    UserCreate,
    UserInDB,
    UserPasswordChange,
    UserPublicResponse,
    UserResponse,
    UserUpdate,
)
from pattern_stack.features.users.service import UserService

__all__ = [
    "User",
    "UserCreate",
    "UserInDB",
    "UserPasswordChange",
    "UserPublicResponse",
    "UserResponse",
    "UserService",
    "UserUpdate",
]
