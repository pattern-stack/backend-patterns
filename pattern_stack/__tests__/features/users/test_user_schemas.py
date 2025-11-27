"""Tests for User schemas."""

import pytest
from pydantic import ValidationError

from pattern_stack.features.users import UserCreate, UserResponse, UserUpdate
from pattern_stack.features.users.schemas import UserPublicResponse


@pytest.mark.unit
class TestUserCreateSchema:
    """Test suite for UserCreate schema."""

    def test_valid_user_create(self) -> None:
        """UserCreate should accept valid data."""
        data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
        }
        user = UserCreate(**data)
        assert user.first_name == "John"
        assert user.last_name == "Doe"
        assert user.email == "john@example.com"

    def test_user_create_with_all_fields(self) -> None:
        """UserCreate should accept all optional fields."""
        data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
            "phone": "+1-555-0123",
            "display_name": "Johnny",
            "password_hash": "hashed_value",
        }
        user = UserCreate(**data)
        assert user.phone == "+1-555-0123"
        assert user.display_name == "Johnny"
        assert user.password_hash == "hashed_value"

    def test_user_create_requires_first_name(self) -> None:
        """UserCreate should require first_name."""
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                last_name="Doe",
                email="john@example.com",
            )
        assert "first_name" in str(exc_info.value)

    def test_user_create_requires_last_name(self) -> None:
        """UserCreate should require last_name."""
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                first_name="John",
                email="john@example.com",
            )
        assert "last_name" in str(exc_info.value)

    def test_user_create_requires_email(self) -> None:
        """UserCreate should require email."""
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                first_name="John",
                last_name="Doe",
            )
        assert "email" in str(exc_info.value)

    def test_user_create_validates_email_format(self) -> None:
        """UserCreate should validate email format."""
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                first_name="John",
                last_name="Doe",
                email="invalid-email",
            )
        assert "email" in str(exc_info.value)

    def test_user_create_first_name_max_length(self) -> None:
        """UserCreate should enforce first_name max length."""
        with pytest.raises(ValidationError):
            UserCreate(
                first_name="x" * 101,
                last_name="Doe",
                email="john@example.com",
            )

    def test_user_create_last_name_max_length(self) -> None:
        """UserCreate should enforce last_name max length."""
        with pytest.raises(ValidationError):
            UserCreate(
                first_name="John",
                last_name="x" * 101,
                email="john@example.com",
            )


@pytest.mark.unit
class TestUserUpdateSchema:
    """Test suite for UserUpdate schema."""

    def test_user_update_all_fields_optional(self) -> None:
        """UserUpdate should allow all fields to be optional."""
        user = UserUpdate()
        assert user.first_name is None
        assert user.last_name is None
        assert user.email is None

    def test_user_update_partial_update(self) -> None:
        """UserUpdate should accept partial updates."""
        user = UserUpdate(first_name="Jane")
        assert user.first_name == "Jane"
        assert user.last_name is None

    def test_user_update_validates_email(self) -> None:
        """UserUpdate should validate email format if provided."""
        with pytest.raises(ValidationError):
            UserUpdate(email="invalid-email")

    def test_user_update_is_active(self) -> None:
        """UserUpdate should allow updating is_active."""
        user = UserUpdate(is_active=False)
        assert user.is_active is False

    def test_user_update_oauth_accounts(self) -> None:
        """UserUpdate should allow updating oauth_accounts."""
        oauth = {"google": {"id": "123"}}
        user = UserUpdate(oauth_accounts=oauth)
        assert user.oauth_accounts == oauth


@pytest.mark.unit
class TestUserResponseSchema:
    """Test suite for UserResponse schema."""

    def test_user_response_from_attributes(self) -> None:
        """UserResponse should support from_attributes mode."""
        from datetime import UTC, datetime
        from unittest.mock import MagicMock
        from uuid import uuid4

        # Create a mock User object
        mock_user = MagicMock()
        mock_user.id = uuid4()
        mock_user.reference_number = "USR-2025-ABC123"
        mock_user.first_name = "John"
        mock_user.last_name = "Doe"
        mock_user.display_name = "John Doe"
        mock_user.email = "john@example.com"
        mock_user.phone = None
        mock_user.actor_type = "user"
        mock_user.is_active = True
        mock_user.oauth_accounts = {}
        mock_user.activity_count = 0
        mock_user.last_activity_at = None
        mock_user.created_at = datetime.now(UTC)
        mock_user.updated_at = None

        response = UserResponse.model_validate(mock_user)

        assert response.id == mock_user.id
        assert response.first_name == "John"
        assert response.last_name == "Doe"
        assert response.full_name == "John Doe"

    def test_user_response_full_name_computed(self) -> None:
        """UserResponse full_name should be computed."""
        from datetime import UTC, datetime
        from uuid import uuid4

        data = {
            "id": uuid4(),
            "reference_number": "USR-2025-ABC123",
            "first_name": "Jane",
            "last_name": "Smith",
            "display_name": "Jane Smith",
            "email": "jane@example.com",
            "phone": None,
            "actor_type": "user",
            "is_active": True,
            "oauth_accounts": {},
            "activity_count": 0,
            "last_activity_at": None,
            "created_at": datetime.now(UTC),
            "updated_at": None,
        }
        response = UserResponse(**data)
        assert response.full_name == "Jane Smith"


@pytest.mark.unit
class TestUserPublicResponseSchema:
    """Test suite for UserPublicResponse schema."""

    def test_user_public_response_limited_fields(self) -> None:
        """UserPublicResponse should only include public fields."""
        from uuid import uuid4

        data = {
            "id": uuid4(),
            "reference_number": "USR-2025-ABC123",
            "first_name": "John",
            "last_name": "Doe",
            "display_name": "John Doe",
        }
        response = UserPublicResponse(**data)

        assert response.id == data["id"]
        assert response.first_name == "John"
        assert response.full_name == "John Doe"

        # These fields should not be present
        assert not hasattr(response, "email")
        assert not hasattr(response, "is_active")
        assert not hasattr(response, "password_hash")
