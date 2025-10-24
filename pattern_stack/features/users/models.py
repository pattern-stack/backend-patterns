"""User model for the users feature."""

from datetime import datetime
from typing import Any

from sqlalchemy import Index, func

from pattern_stack.atoms.data.models import BaseModel, SoftDeleteMixin, TimestampMixin
from pattern_stack.atoms.patterns.fields import Field


class User(BaseModel, TimestampMixin, SoftDeleteMixin):
    """User model representing application users.

    This model includes core identity, security, and preference fields.
    Additional profile or permission data should be in separate tables.
    """

    __tablename__ = "users"

    # Core Identity
    email: str = Field(str, max_length=255, unique=True, required=True, index=True)
    username: str | None = Field(
        str, max_length=50, unique=True, nullable=True, index=True
    )
    first_name: str = Field(str, max_length=100, required=True)
    last_name: str = Field(str, max_length=100, required=True)
    display_name: str | None = Field(str, max_length=200, nullable=True)

    # Core Security
    hashed_password: str = Field(str, max_length=255, required=True)
    is_active: bool = Field(bool, default=True, required=True, server_default="true")
    is_superuser: bool = Field(
        bool, default=False, required=True, server_default="false"
    )

    # Core Account State
    email_verified_at: datetime | None = Field(datetime, nullable=True)
    locked_at: datetime | None = Field(datetime, nullable=True)
    password_changed_at: datetime | None = Field(datetime, nullable=True)

    # Core Preferences
    timezone: str = Field(
        str, max_length=50, default="UTC", required=True, server_default="UTC"
    )
    locale: str = Field(
        str, max_length=10, default="en-US", required=True, server_default="en-US"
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
