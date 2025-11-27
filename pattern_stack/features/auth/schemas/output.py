"""Output schemas for authentication."""

from typing import ClassVar
from uuid import UUID

from pydantic import BaseModel, computed_field


class UserInfo(BaseModel):
    """Basic user information included in auth responses."""

    id: UUID
    reference_number: str
    first_name: str
    last_name: str
    display_name: str
    email: str

    @computed_field  # type: ignore[prop-decorator]
    @property
    def full_name(self) -> str:
        """Get user's full name."""
        return f"{self.first_name} {self.last_name}"

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class TokenResponse(BaseModel):
    """Schema for token responses (login/register success)."""

    user: UserInfo
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

    class Config:
        """Pydantic configuration."""

        json_schema_extra: ClassVar = {
            "example": {
                "user": {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "reference_number": "USR-2025-ABC123",
                    "first_name": "John",
                    "last_name": "Doe",
                    "display_name": "John Doe",
                    "email": "john.doe@example.com",
                },
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
            }
        }


class RefreshResult(BaseModel):
    """Schema for token refresh responses."""

    access_token: str
    token_type: str = "bearer"


class AuthResult(BaseModel):
    """Internal auth result used by AuthAPI.

    This is the internal representation returned by AuthAPI methods,
    which is then transformed to TokenResponse for HTTP responses.
    """

    user_id: UUID
    user_email: str
    user_first_name: str
    user_last_name: str
    user_display_name: str
    user_reference_number: str
    access_token: str
    refresh_token: str

    def to_token_response(self) -> TokenResponse:
        """Convert to HTTP response format."""
        return TokenResponse(
            user=UserInfo(
                id=self.user_id,
                reference_number=self.user_reference_number,
                first_name=self.user_first_name,
                last_name=self.user_last_name,
                display_name=self.user_display_name,
                email=self.user_email,
            ),
            access_token=self.access_token,
            refresh_token=self.refresh_token,
        )
