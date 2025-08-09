"""SQLAlchemy models for authentication feature.

Pure data models with no behavior methods, following Atomic Architecture principles.
All models inherit from BaseModel which provides UUID, timestamps, and soft-delete.
"""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.models import BaseModel


class AuthToken(BaseModel):
    """Tracks JWT tokens for blacklisting and revocation.

    Stores the JWT ID (jti) to enable token blacklisting without storing
    the full token. Supports both access and refresh token tracking.
    """

    __tablename__ = "auth_tokens"

    # Token identification
    token_jti: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    token_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # "access" or "refresh"

    # Lifecycle
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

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
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)  # IPv4 or IPv6
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    attempted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    # Optional details
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(
        String(255), nullable=True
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
    session_id: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )

    # Lifecycle
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    last_activity: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    # Client information
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Optional metadata
    device_name: Mapped[str | None] = mapped_column(
        String(255), nullable=True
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
    token_hash: Mapped[str] = mapped_column(
        Text, unique=True, nullable=False
    )  # SHA-256 hash of the refresh token for security
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )

    # Lifecycle
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )  # For one-time use
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Token family for rotation tracking
    family_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True, index=True
    )  # Track token rotation chains
    generation: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )  # Generation number within family for security auditing

    # Indexes for token queries
    __table_args__ = (
        Index("ix_refresh_tokens_user_revoked", "user_id", "revoked_at"),
        Index("ix_refresh_tokens_expires", "expires_at"),
    )
