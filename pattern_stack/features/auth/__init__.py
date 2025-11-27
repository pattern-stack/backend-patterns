"""Blessed auth feature for Pattern Stack.

Provides authentication schemas and types for the auth molecule layer.
The actual authentication logic lives in pattern_stack.molecules.apis.auth.
"""

from pattern_stack.features.auth.exceptions import (
    AuthError,
    EmailAlreadyRegisteredError,
    InvalidRefreshTokenError,
    InvalidTokenError,
    WeakPasswordError,
)
from pattern_stack.features.auth.schemas import (
    AuthResult,
    LoginRequest,
    RefreshRequest,
    RefreshResult,
    RegisterRequest,
    TokenResponse,
)

__all__ = [
    # Exceptions
    "AuthError",
    # Schemas
    "AuthResult",
    "EmailAlreadyRegisteredError",
    "InvalidRefreshTokenError",
    "InvalidTokenError",
    "LoginRequest",
    "RefreshRequest",
    "RefreshResult",
    "RegisterRequest",
    "TokenResponse",
    "WeakPasswordError",
]
