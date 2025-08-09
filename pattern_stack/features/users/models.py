"""User model for the users feature."""

from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.models import BaseModel, SoftDeleteMixin, TimestampMixin


class User(BaseModel, TimestampMixin, SoftDeleteMixin):
    """User model representing application users.

    This model includes core identity, security, and preference fields.
    Additional profile or permission data should be in separate tables.
    """

    __tablename__ = "users"

    # Core Identity
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    username: Mapped[str | None] = mapped_column(
        String(50), unique=True, nullable=True, index=True
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # Core Security
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, server_default="true"
    )
    is_superuser: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, server_default="false"
    )

    # Core Account State
    email_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    locked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    password_changed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Core Preferences
    timezone: Mapped[str] = mapped_column(
        String(50), default="UTC", nullable=False, server_default="UTC"
    )
    locale: Mapped[str] = mapped_column(
        String(10), default="en-US", nullable=False, server_default="en-US"
    )

    # Additional indexes for performance
    __table_args__ = (
        Index("ix_users_email_active", "email", "is_active"),
        Index("ix_users_username_active", "username", "is_active"),
        # Functional index for case-insensitive email searches (non-unique for compatibility)
        Index("ix_users_email_lower", func.lower("email")),
    )

    def __init__(self, **kwargs: Any) -> None:
        """Initialize user with default values."""
        # Set defaults if not provided
        if "is_active" not in kwargs:
            kwargs["is_active"] = True
        if "is_superuser" not in kwargs:
            kwargs["is_superuser"] = False
        if "timezone" not in kwargs:
            kwargs["timezone"] = "UTC"
        if "locale" not in kwargs:
            kwargs["locale"] = "en-US"

        super().__init__(**kwargs)
