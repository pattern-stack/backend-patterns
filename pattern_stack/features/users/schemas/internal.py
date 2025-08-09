"""Internal schemas for user data."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


class UserInDB(BaseModel):
    """Internal schema representing user in database."""

    model_config = ConfigDict(from_attributes=True)

    # From BaseModel mixin
    id: uuid.UUID

    # Core Identity
    email: EmailStr
    username: str | None
    first_name: str
    last_name: str
    display_name: str | None

    # Core Security
    hashed_password: str
    is_active: bool
    is_superuser: bool

    # Core Account State
    email_verified_at: datetime | None
    locked_at: datetime | None
    password_changed_at: datetime | None

    # Core Preferences
    timezone: str
    locale: str

    # From mixins
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None
