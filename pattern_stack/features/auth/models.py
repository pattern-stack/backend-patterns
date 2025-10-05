"""SQLAlchemy models for authentication feature.

Pure data models with no behavior methods, following Atomic Architecture principles.
All models inherit from BaseModel which provides UUID, timestamps, and soft-delete.
"""

import uuid
from datetime import datetime

from sqlalchemy import Index

from pattern_stack.atoms.data.models import BaseModel
from pattern_stack.atoms.patterns.fields import Field


class AuthToken(BaseModel):
    """Tracks JWT tokens for blacklisting and revocation.

    Stores the JWT ID (jti) to enable token blacklisting without storing
    the full token. Supports both access and refresh token tracking.
    """

    __tablename__ = "auth_tokens"

    # Token identification
    token_jti: str = Field(str, max_length=255, unique=True, required=True, index=True)
    user_id: uuid.UUID = Field(uuid.UUID, required=True, index=True)
    token_type: str = Field(str, max_length=50, required=True)  # "access" or "refresh"

    # Lifecycle
    expires_at: datetime = Field(datetime, required=True)
    revoked_at: datetime | None = Field(datetime, nullable=True)

    # Indexes for common queries
    __table_args__ = (
        Index("ix_auth_tokens_user_revoked", "user_id", "revoked_at"),
        Index("ix_auth_tokens_expires", "expires_at"),
    )


class LoginAttempt(BaseModel):
    """Tracks login attempts for rate limiting and security monitoring.

    Records both successful and failed login attempts to enable
    account lockout policies and security auditing.
    """

    __tablename__ = "login_attempts"

    # Attempt details
    email: str = Field(str, max_length=255, required=True, index=True)
    ip_address: str = Field(str, max_length=45, required=True)  # IPv4 or IPv6
    success: bool = Field(bool, required=True, default=False)
    attempted_at: datetime = Field(datetime, required=True, index=True)

    # Optional details
    user_agent: str | None = Field(str, nullable=True)
    failure_reason: str | None = Field(
        str, max_length=255, nullable=True
    )  # "invalid_password", "account_locked", etc.

    # Indexes for lockout queries
    __table_args__ = (
        Index("ix_login_attempts_email_time", "email", "attempted_at"),
        Index("ix_login_attempts_ip_time", "ip_address", "attempted_at"),
        Index(
            "ix_login_attempts_lockout", "email", "attempted_at", "success"
        ),  # Optimized for lockout queries
    )


class Session(BaseModel):
    """Manages user sessions for multi-device support and session invalidation.

    Tracks active user sessions across different devices and browsers,
    enabling features like "logout everywhere" and session management.
    """

    __tablename__ = "sessions"

    # Session identification
    session_id: str = Field(str, max_length=255, unique=True, required=True, index=True)
    user_id: uuid.UUID = Field(uuid.UUID, required=True, index=True)

    # Lifecycle
    expires_at: datetime = Field(datetime, required=True)
    last_activity: datetime = Field(datetime, required=True)

    # Client information
    ip_address: str = Field(str, max_length=45, required=True)
    user_agent: str | None = Field(str, nullable=True)

    # Optional metadata
    device_name: str | None = Field(
        str, max_length=255, nullable=True
    )  # "John's iPhone", "Work Laptop"

    # Indexes for session queries
    __table_args__ = (
        Index("ix_sessions_user_expires", "user_id", "expires_at"),
        Index("ix_sessions_last_activity", "last_activity"),
    )


class RefreshToken(BaseModel):
    """Manages refresh tokens for secure token rotation.

    Stores refresh tokens with additional metadata to support
    token rotation and one-time use policies.
    """

    __tablename__ = "refresh_tokens"

    # Token data
    token_hash: str = Field(
        str, unique=True, required=True
    )  # SHA-256 hash of the refresh token for security
    user_id: uuid.UUID = Field(uuid.UUID, required=True, index=True)

    # Lifecycle
    expires_at: datetime = Field(datetime, required=True)
    used_at: datetime | None = Field(datetime, nullable=True)  # For one-time use
    revoked_at: datetime | None = Field(datetime, nullable=True)

    # Token family for rotation tracking
    family_id: str | None = Field(
        str, max_length=255, nullable=True, index=True
    )  # Track token rotation chains
    generation: int = Field(
        int, required=True, default=0
    )  # Generation number within family for security auditing

    # Indexes for token queries
    __table_args__ = (
        Index("ix_refresh_tokens_user_revoked", "user_id", "revoked_at"),
        Index("ix_refresh_tokens_expires", "expires_at"),
    )
