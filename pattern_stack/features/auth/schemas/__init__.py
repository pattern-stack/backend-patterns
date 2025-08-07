"""Authentication schemas organized by type.

Re-exports all schemas for convenient importing.
"""

# Input schemas - requests coming into the system
from pattern_stack.features.auth.schemas.input import (
    CreateSessionRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RevokeTokenRequest,
)

# Internal schemas - used within the auth system
from pattern_stack.features.auth.schemas.internal import (
    SessionInDB,
    TokenClaims,
    TokenInDB,
    TokenPair,
    TokenPayload,
)

# Output schemas - responses going out of the system
from pattern_stack.features.auth.schemas.output import (
    LoginResponse,
    LogoutResponse,
    RefreshResponse,
    SessionResponse,
    TokenResponse,
    TokenValidationResponse,
)

# Specialized schemas - analytics and reporting
from pattern_stack.features.auth.schemas.specialized import (
    AuthMetrics,
    LoginAttemptStats,
    SecurityEvent,
    SessionInfo,
    TokenStats,
)

__all__ = [
    # Specialized
    "AuthMetrics",
    # Input
    "CreateSessionRequest",
    # Specialized
    "LoginAttemptStats",
    # Input
    "LoginRequest",
    # Output
    "LoginResponse",
    # Input
    "LogoutRequest",
    # Output
    "LogoutResponse",
    # Input
    "RefreshRequest",
    # Output
    "RefreshResponse",
    # Input
    "RevokeTokenRequest",
    # Specialized
    "SecurityEvent",
    # Internal
    "SessionInDB",
    # Specialized
    "SessionInfo",
    # Output
    "SessionResponse",
    # Internal
    "TokenClaims",
    "TokenInDB",
    "TokenPair",
    "TokenPayload",
    # Output
    "TokenResponse",
    # Specialized
    "TokenStats",
    # Output
    "TokenValidationResponse",
]
