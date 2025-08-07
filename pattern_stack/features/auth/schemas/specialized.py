"""Specialized schemas for authentication analytics and reporting.

These schemas provide aggregated data and statistics for
monitoring, security analysis, and user interfaces.
"""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SessionInfo(BaseModel):
    """Detailed session information for management interfaces.

    Provides comprehensive session data for user-facing
    session management features.
    """

    session_id: str = Field(..., description="Unique session identifier")
    user_id: uuid.UUID = Field(..., description="User UUID")
    created_at: datetime = Field(..., description="Session creation timestamp")
    last_activity: datetime = Field(..., description="Last activity timestamp")
    expires_at: datetime = Field(..., description="Session expiration timestamp")
    ip_address: str = Field(..., description="IP address")
    user_agent: str | None = Field(default=None, description="User agent string")
    device_name: str | None = Field(default=None, description="Friendly device name")
    location: str | None = Field(
        default=None, description="Approximate location from IP"
    )
    is_current: bool = Field(
        default=False, description="Whether this is the current session"
    )
    is_active: bool = Field(..., description="Whether session is still active")


class LoginAttemptStats(BaseModel):
    """Aggregated login attempt statistics for security monitoring.

    Provides summary data about login attempts for a given
    email address, used for lockout decisions and monitoring.
    """

    email: str = Field(..., description="Email address being analyzed")
    total_attempts: int = Field(..., description="Total login attempts in window")
    failed_attempts: int = Field(..., description="Number of failed attempts")
    successful_attempts: int = Field(..., description="Number of successful attempts")
    last_attempt: datetime | None = Field(
        default=None, description="Timestamp of most recent attempt"
    )
    last_success: datetime | None = Field(
        default=None, description="Timestamp of last successful login"
    )
    last_failure: datetime | None = Field(
        default=None, description="Timestamp of last failed attempt"
    )
    is_locked: bool = Field(..., description="Whether account is currently locked")
    lock_expires_at: datetime | None = Field(
        default=None, description="When the lockout expires"
    )
    unique_ips: list[str] = Field(
        default_factory=list, description="Unique IP addresses used"
    )


class TokenStats(BaseModel):
    """Token usage statistics for monitoring.

    Provides insights into token usage patterns
    for security and performance monitoring.
    """

    user_id: uuid.UUID = Field(..., description="User UUID")
    active_access_tokens: int = Field(..., description="Number of active access tokens")
    active_refresh_tokens: int = Field(
        ..., description="Number of active refresh tokens"
    )
    revoked_tokens: int = Field(..., description="Number of revoked tokens")
    expired_tokens: int = Field(..., description="Number of expired tokens")
    last_token_issued: datetime | None = Field(
        default=None, description="When the last token was issued"
    )
    last_token_revoked: datetime | None = Field(
        default=None, description="When the last token was revoked"
    )


class SecurityEvent(BaseModel):
    """Security event for audit logging.

    Represents security-relevant events in the
    authentication system for audit trails.
    """

    event_type: str = Field(..., description="Type of security event")
    user_id: uuid.UUID | None = Field(
        default=None, description="Associated user if applicable"
    )
    ip_address: str = Field(..., description="Client IP address")
    user_agent: str | None = Field(default=None, description="User agent string")
    timestamp: datetime = Field(..., description="Event timestamp")
    details: dict[str, Any] = Field(
        default_factory=dict, description="Additional event details"
    )
    severity: str = Field(
        default="info", description="Event severity: info, warning, error, critical"
    )


class AuthMetrics(BaseModel):
    """Authentication system metrics for monitoring.

    Provides system-wide metrics for monitoring
    authentication service health and performance.
    """

    total_users_authenticated: int = Field(
        ..., description="Users with active sessions"
    )
    total_active_sessions: int = Field(..., description="Total active sessions")
    total_active_tokens: int = Field(..., description="Total active tokens")
    login_attempts_last_hour: int = Field(
        ..., description="Login attempts in last hour"
    )
    failed_attempts_last_hour: int = Field(
        ..., description="Failed attempts in last hour"
    )
    tokens_issued_last_hour: int = Field(..., description="Tokens issued in last hour")
    tokens_revoked_last_hour: int = Field(
        ..., description="Tokens revoked in last hour"
    )
    average_session_duration: float = Field(
        ..., description="Average session duration in minutes"
    )
    locked_accounts: int = Field(..., description="Number of locked accounts")
