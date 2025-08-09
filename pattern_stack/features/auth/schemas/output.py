"""Output schemas for authentication responses.

These schemas define the structure of data going OUT of the auth system
to API responses or other external consumers.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class LoginResponse(BaseModel):
    """Response schema for successful login.

    Returns the complete authentication package including
    access token, refresh token, and session information.
    """

    access_token: str = Field(..., description="JWT access token for API requests")
    refresh_token: str = Field(
        ..., description="Refresh token for obtaining new access tokens"
    )
    token_type: str = Field(
        default="bearer", description="Token type for Authorization header"
    )
    expires_in: int = Field(..., description="Access token expiration time in seconds")
    session_id: str | None = Field(
        default=None, description="Session identifier for session management"
    )


class RefreshResponse(BaseModel):
    """Response schema for token refresh operation.

    Returns a new access token and optionally a new refresh token
    if token rotation is enabled.
    """

    access_token: str = Field(..., description="New JWT access token")
    expires_in: int = Field(..., description="Access token expiration time in seconds")
    refresh_token: str | None = Field(
        default=None, description="New refresh token if rotation is enabled"
    )


class TokenResponse(BaseModel):
    """Generic token response schema.

    Used for returning individual tokens with their metadata.
    """

    token: str = Field(..., description="The token value")
    expires_at: datetime = Field(..., description="Token expiration timestamp")
    token_type: str = Field(default="bearer", description="Token type")


class LogoutResponse(BaseModel):
    """Response schema for logout operation.

    Confirms successful logout with details about
    the scope of the logout operation.
    """

    message: str = Field(
        default="Successfully logged out", description="Confirmation message"
    )
    tokens_revoked: int = Field(..., description="Number of tokens revoked")
    sessions_terminated: int = Field(..., description="Number of sessions terminated")


class SessionResponse(BaseModel):
    """Response schema for session information.

    Returns details about a user session for session
    management interfaces.
    """

    session_id: str = Field(..., description="Unique session identifier")
    user_id: str = Field(..., description="User UUID associated with session")
    created_at: datetime = Field(..., description="Session creation timestamp")
    last_activity: datetime = Field(..., description="Last activity timestamp")
    expires_at: datetime = Field(..., description="Session expiration timestamp")
    ip_address: str = Field(..., description="IP address of session")
    user_agent: str | None = Field(default=None, description="User agent string")
    device_name: str | None = Field(default=None, description="Friendly device name")
    is_current: bool = Field(
        default=False, description="Whether this is the current session"
    )


class TokenValidationResponse(BaseModel):
    """Response schema for token validation.

    Returns validation status and token metadata
    for introspection endpoints.
    """

    valid: bool = Field(..., description="Whether the token is valid")
    user_id: str | None = Field(default=None, description="User UUID if token is valid")
    token_type: str | None = Field(
        default=None, description="Type of token (access/refresh)"
    )
    expires_at: datetime | None = Field(
        default=None, description="Token expiration if valid"
    )
    issued_at: datetime | None = Field(
        default=None, description="Token issue timestamp if valid"
    )
