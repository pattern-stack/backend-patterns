"""Input schemas for authentication."""

from typing import ClassVar

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """Schema for login requests."""

    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(
        ..., min_length=1, max_length=128, description="User's password"
    )

    class Config:
        """Pydantic configuration."""

        json_schema_extra: ClassVar = {
            "example": {
                "email": "user@example.com",
                "password": "secure_password123",
            }
        }


class RegisterRequest(BaseModel):
    """Schema for user registration requests."""

    first_name: str = Field(
        ..., min_length=1, max_length=100, description="User's first name"
    )
    last_name: str = Field(
        ..., min_length=1, max_length=100, description="User's last name"
    )
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(
        ..., min_length=8, max_length=128, description="User's password"
    )

    class Config:
        """Pydantic configuration."""

        json_schema_extra: ClassVar = {
            "example": {
                "first_name": "John",
                "last_name": "Doe",
                "email": "john.doe@example.com",
                "password": "secure_password123",
            }
        }


class RefreshRequest(BaseModel):
    """Schema for token refresh requests."""

    refresh_token: str = Field(..., description="Refresh token to exchange")

    class Config:
        """Pydantic configuration."""

        json_schema_extra: ClassVar = {
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            }
        }
