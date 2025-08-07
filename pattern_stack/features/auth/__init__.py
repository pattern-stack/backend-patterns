"""Authentication feature - Data services for auth-related models.

This feature handles all authentication-related data operations including:
- Token management (access and refresh tokens)
- Session tracking
- Login attempt monitoring
- Token blacklisting

This is a pure data service layer with no knowledge of HTTP or other protocols.
Authentication dependencies and FastAPI integration belong in the organisms layer.
"""

from pattern_stack.features.auth.service import AuthService

__all__ = [
    "AuthService",
    # Schemas are re-exported from schemas/__init__.py
]
