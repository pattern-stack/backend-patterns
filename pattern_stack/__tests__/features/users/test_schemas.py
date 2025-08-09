"""Tests for User schemas validation."""

import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from pattern_stack.features.users.schemas import (
    UserCreate,
    UserInDB,
    UserPasswordChange,
    UserPublicResponse,
    UserResponse,
    UserUpdate,
)


@pytest.mark.unit
class TestUserCreateSchema:
    """Test UserCreate input schema."""

    def test_user_create_required_fields(self) -> None:
        """Test UserCreate with all required fields."""
        user_data = UserCreate(
            email="test@example.com",
            password="SecurePass123!",
            first_name="Test",
            last_name="User",
        )

        assert user_data.email == "test@example.com"
        assert user_data.password == "SecurePass123!"
        assert user_data.first_name == "Test"
        assert user_data.last_name == "User"
        assert user_data.username is None
        assert user_data.display_name is None
        assert user_data.timezone == "UTC"
        assert user_data.locale == "en-US"

    def test_user_create_with_optional_fields(self) -> None:
        """Test UserCreate with optional fields."""
        user_data = UserCreate(
            email="test@example.com",
            password="SecurePass123!",
            first_name="Test",
            last_name="User",
            username="testuser",
            display_name="Test Display",
            timezone="America/New_York",
            locale="fr-FR",
        )

        assert user_data.username == "testuser"
        assert user_data.display_name == "Test Display"
        assert user_data.timezone == "America/New_York"
        assert user_data.locale == "fr-FR"

    def test_user_create_email_validation(self) -> None:
        """Test email validation in UserCreate."""
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="invalid-email",
                password="SecurePass123!",
                first_name="Test",
                last_name="User",
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("email",) for error in errors)

    def test_user_create_missing_required_fields(self) -> None:
        """Test UserCreate with missing required fields."""
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(email="test@example.com")  # type: ignore[call-arg]

        errors = exc_info.value.errors()
        assert len(errors) >= 3  # password, first_name, last_name

    def test_user_create_password_validation(self) -> None:
        """Test password validation rules."""
        # Too short password
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="test@example.com",
                password="short",
                first_name="Test",
                last_name="User",
            )

        errors = exc_info.value.errors()
        assert any("password" in str(error) for error in errors)

    def test_user_create_timezone_validation(self) -> None:
        """Test timezone validation."""
        # Invalid timezone should raise error
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="test@example.com",
                password="SecurePass123!",
                first_name="Test",
                last_name="User",
                timezone="Invalid/Timezone",
            )

        errors = exc_info.value.errors()
        assert any("timezone" in str(error) for error in errors)

    def test_user_create_locale_validation(self) -> None:
        """Test locale validation."""
        # Valid locale formats
        user = UserCreate(
            email="test@example.com",
            password="SecurePass123!",
            first_name="Test",
            last_name="User",
            locale="en-GB",
        )
        assert user.locale == "en-GB"


@pytest.mark.unit
class TestUserUpdateSchema:
    """Test UserUpdate input schema."""

    def test_user_update_all_optional(self) -> None:
        """Test that all fields in UserUpdate are optional."""
        user_update = UserUpdate()
        assert user_update.email is None
        assert user_update.username is None
        assert user_update.first_name is None
        assert user_update.last_name is None
        assert user_update.display_name is None
        assert user_update.timezone is None
        assert user_update.locale is None
        assert user_update.is_active is None

    def test_user_update_partial_fields(self) -> None:
        """Test UserUpdate with partial fields."""
        user_update = UserUpdate(
            first_name="Updated",
            display_name="New Display",
        )

        assert user_update.first_name == "Updated"
        assert user_update.display_name == "New Display"
        assert user_update.email is None
        assert user_update.last_name is None

    def test_user_update_email_validation(self) -> None:
        """Test email validation in UserUpdate."""
        with pytest.raises(ValidationError) as exc_info:
            UserUpdate(email="invalid-email")

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("email",) for error in errors)

    def test_user_update_excludes_password(self) -> None:
        """Test that UserUpdate doesn't include password field."""
        assert not hasattr(UserUpdate, "password")
        assert not hasattr(UserUpdate, "hashed_password")


@pytest.mark.unit
class TestUserPasswordChangeSchema:
    """Test UserPasswordChange input schema."""

    def test_password_change_required_fields(self) -> None:
        """Test UserPasswordChange with required fields."""
        password_change = UserPasswordChange(
            current_password="OldPass123!",
            new_password="NewPass456!",
        )

        assert password_change.current_password == "OldPass123!"
        assert password_change.new_password == "NewPass456!"

    def test_password_change_validation(self) -> None:
        """Test password validation in UserPasswordChange."""
        # New password too short
        with pytest.raises(ValidationError) as exc_info:
            UserPasswordChange(
                current_password="OldPass123!",
                new_password="short",
            )

        errors = exc_info.value.errors()
        assert any("new_password" in str(error) for error in errors)

    def test_password_change_same_password(self) -> None:
        """Test that same password validation."""
        with pytest.raises(ValidationError) as exc_info:
            UserPasswordChange(
                current_password="SamePass123!",
                new_password="SamePass123!",
            )

        errors = exc_info.value.errors()
        assert any("different" in str(error).lower() for error in errors)


@pytest.mark.unit
class TestUserInDBSchema:
    """Test UserInDB internal schema."""

    def test_user_in_db_all_fields(self) -> None:
        """Test UserInDB with all database fields."""
        user_id = uuid.uuid4()
        now = datetime.now(UTC)

        user_db = UserInDB(
            id=user_id,
            email="test@example.com",
            username="testuser",
            first_name="Test",
            last_name="User",
            display_name="Test Display",
            hashed_password="$2b$12$hashed",
            is_active=True,
            is_superuser=False,
            email_verified_at=now,
            locked_at=None,
            password_changed_at=now,
            timezone="UTC",
            locale="en-US",
            created_at=now,
            updated_at=now,
            deleted_at=None,
        )

        assert user_db.id == user_id
        assert user_db.email == "test@example.com"
        assert user_db.hashed_password == "$2b$12$hashed"
        assert user_db.created_at == now


@pytest.mark.unit
class TestUserResponseSchema:
    """Test UserResponse output schema."""

    def test_user_response_excludes_password(self) -> None:
        """Test that UserResponse excludes hashed_password."""
        user_id = uuid.uuid4()
        now = datetime.now(UTC)

        user_response = UserResponse(
            id=user_id,
            email="test@example.com",
            username="testuser",
            first_name="Test",
            last_name="User",
            display_name="Test Display",
            is_active=True,
            is_superuser=False,
            email_verified_at=now,
            locked_at=None,
            password_changed_at=now,
            timezone="UTC",
            locale="en-US",
            created_at=now,
            updated_at=now,
        )

        assert not hasattr(user_response, "hashed_password")
        assert user_response.id == user_id
        assert user_response.email == "test@example.com"

    def test_user_response_optional_fields(self) -> None:
        """Test UserResponse with nullable fields."""
        user_id = uuid.uuid4()
        now = datetime.now(UTC)

        user_response = UserResponse(
            id=user_id,
            email="test@example.com",
            username=None,
            first_name="Test",
            last_name="User",
            display_name=None,
            is_active=True,
            is_superuser=False,
            email_verified_at=None,
            locked_at=None,
            password_changed_at=now,
            timezone="UTC",
            locale="en-US",
            created_at=now,
            updated_at=now,
        )

        assert user_response.username is None
        assert user_response.display_name is None
        assert user_response.email_verified_at is None


@pytest.mark.unit
class TestUserPublicResponseSchema:
    """Test UserPublicResponse output schema."""

    def test_user_public_response_limited_fields(self) -> None:
        """Test that UserPublicResponse only includes public fields."""
        user_id = uuid.uuid4()

        user_public = UserPublicResponse(
            id=user_id,
            username="testuser",
            display_name="Test User",
        )

        assert user_public.id == user_id
        assert user_public.username == "testuser"
        assert user_public.display_name == "Test User"

        # Should not have sensitive fields
        assert not hasattr(user_public, "email")
        assert not hasattr(user_public, "hashed_password")
        assert not hasattr(user_public, "is_superuser")
        assert not hasattr(user_public, "locked_at")

    def test_user_public_response_optional_username(self) -> None:
        """Test UserPublicResponse with optional username."""
        user_id = uuid.uuid4()

        user_public = UserPublicResponse(
            id=user_id,
            username=None,
            display_name="Display Only",
        )

        assert user_public.username is None
        assert user_public.display_name == "Display Only"
