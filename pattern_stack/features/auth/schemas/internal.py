"""Internal schemas for authentication data structures.

These schemas are used internally within the auth system for
data transformation and processing. They are not exposed directly
to external consumers.
"""

import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, Field


class TokenPayload(BaseModel):
    """JWT token payload structure.

    Represents the decoded contents of a JWT token,
    following standard JWT claims.
    """

    sub: str = Field(..., description="Subject - typically the user ID")
    exp: datetime = Field(..., description="Expiration timestamp")
    iat: datetime = Field(..., description="Issued at timestamp")
    jti: str = Field(..., description="JWT ID for blacklisting")
    type: str = Field(..., description="Token type: 'access' or 'refresh'")

    @property
    def user_id(self) -> uuid.UUID:
        """Extract user ID from subject claim."""
        return uuid.UUID(self.sub)

    @property
    def is_expired(self) -> bool:
        """Check if token has expired."""
        return datetime.now(UTC) > self.exp


class TokenClaims(BaseModel):
    """Extended token claims for authorization.

    Additional claims beyond standard JWT fields,
    used for authorization and user context.
    """

    user_id: uuid.UUID = Field(..., description="User UUID")
    email: str = Field(..., description="User's email address")
    permissions: list[str] = Field(
        default_factory=list, description="List of permission strings"
    )
    roles: list[str] = Field(default_factory=list, description="List of role names")
    session_id: str | None = Field(
        default=None, description="Associated session ID if applicable"
    )


class TokenPair(BaseModel):
    """Internal representation of access/refresh token pair.

    Used when generating new tokens after login or refresh.
    """

    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="Refresh token")
    access_expires_at: datetime = Field(..., description="Access token expiration")
    refresh_expires_at: datetime = Field(..., description="Refresh token expiration")


class TokenInDB(BaseModel):
    """Internal schema for token database records.

    Represents how tokens are stored in the database
    for blacklisting and tracking.
    """

    id: uuid.UUID = Field(..., description="Record UUID")
    token_jti: str = Field(..., description="JWT ID")
    user_id: uuid.UUID = Field(..., description="User UUID")
    token_type: str = Field(..., description="Token type")
    expires_at: datetime = Field(..., description="Expiration timestamp")
    revoked_at: datetime | None = Field(
        default=None, description="Revocation timestamp"
    )
    created_at: datetime = Field(..., description="Creation timestamp")

    @property
    def is_revoked(self) -> bool:
        """Check if token has been revoked."""
        return self.revoked_at is not None

    @property
    def is_valid(self) -> bool:
        """Check if token is still valid."""
        return not self.is_revoked and datetime.now(UTC) < self.expires_at


class SessionInDB(BaseModel):
    """Internal schema for session database records.

    Represents how sessions are stored and managed
    in the database.
    """

    id: uuid.UUID = Field(..., description="Record UUID")
    session_id: str = Field(..., description="Unique session identifier")
    user_id: uuid.UUID = Field(..., description="User UUID")
    expires_at: datetime = Field(..., description="Session expiration")
    last_activity: datetime = Field(..., description="Last activity timestamp")
    ip_address: str = Field(..., description="Client IP address")
    user_agent: str | None = Field(default=None, description="User agent string")
    device_name: str | None = Field(default=None, description="Friendly device name")
    created_at: datetime = Field(..., description="Creation timestamp")

    @property
    def is_expired(self) -> bool:
        """Check if session has expired."""
        return datetime.now(UTC) > self.expires_at

    @property
    def is_active(self) -> bool:
        """Check if session is still active."""
        return not self.is_expired
