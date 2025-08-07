"""Input schemas for authentication requests.

These schemas define the structure of data coming INTO the auth system
from API requests or other external sources.
"""

from pydantic import BaseModel, EmailStr, Field, field_validator


class LoginRequest(BaseModel):
    """Request schema for user login.

    Supports login via email with password, with optional
    remember_me flag for extended session duration.
    """

    email: EmailStr = Field(..., description="User's email address for authentication")
    password: str = Field(..., min_length=1, description="User's password")
    remember_me: bool = Field(
        default=False, description="Whether to create a longer-lived session"
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        """Normalize email to lowercase for consistency."""
        return v.lower()


class RefreshRequest(BaseModel):
    """Request schema for refreshing access tokens.

    Uses a refresh token to obtain a new access token
    without requiring the user to re-authenticate.
    """

    refresh_token: str = Field(..., min_length=1, description="Valid refresh token")


class LogoutRequest(BaseModel):
    """Request schema for user logout.

    Supports logging out the current session or all sessions
    for enhanced security control.
    """

    token: str = Field(..., min_length=1, description="Current access token to revoke")
    everywhere: bool = Field(
        default=False, description="Whether to logout from all devices/sessions"
    )


class RevokeTokenRequest(BaseModel):
    """Request schema for revoking specific tokens.

    Used for administrative token revocation or
    security incident response.
    """

    token_jti: str = Field(
        ..., min_length=1, description="JWT ID (jti) of token to revoke"
    )
    reason: str | None = Field(
        default=None, max_length=255, description="Optional reason for revocation"
    )


class CreateSessionRequest(BaseModel):
    """Request schema for creating a new session.

    Used internally when establishing new user sessions
    after successful authentication.
    """

    user_id: str = Field(..., description="UUID of authenticated user")
    ip_address: str = Field(..., max_length=45, description="Client IP address")
    user_agent: str | None = Field(default=None, description="Client user agent string")
    device_name: str | None = Field(
        default=None, max_length=255, description="Optional friendly device name"
    )
