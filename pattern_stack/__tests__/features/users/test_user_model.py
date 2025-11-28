"""Tests for the User model."""

import pytest

from pattern_stack.features.users import User


@pytest.mark.unit
class TestUserModel:
    """Test suite for User model."""

    def test_user_inherits_from_actor_pattern(self) -> None:
        """User should inherit from ActorPattern."""
        from pattern_stack.atoms.patterns import ActorPattern

        assert issubclass(User, ActorPattern)

    def test_user_tablename(self) -> None:
        """User should use 'users' tablename."""
        assert User.__tablename__ == "users"

    def test_user_pattern_config(self) -> None:
        """User Pattern config should be correct."""
        assert User.Pattern.entity == "user"
        assert User.Pattern.reference_prefix == "USR"
        assert User.Pattern.track_changes is True
        assert User.Pattern.change_retention == "730d"

    def test_user_pattern_field_defaults(self) -> None:
        """User should have actor_type defaulting to 'user'."""
        assert "actor_type" in User.Pattern.field_defaults
        assert User.Pattern.field_defaults["actor_type"] == "user"

    def test_user_has_required_fields(self) -> None:
        """User should have all required field definitions."""
        # Check field info is captured
        assert "first_name" in User.__pattern_field_info__
        assert "last_name" in User.__pattern_field_info__
        assert "password_hash" in User.__pattern_field_info__
        assert "is_active" in User.__pattern_field_info__
        assert "oauth_accounts" in User.__pattern_field_info__

    def test_user_field_types(self) -> None:
        """User field types should be correct."""
        types = User.__pattern_field_types__
        assert types["first_name"] is str
        assert types["last_name"] is str
        assert types["password_hash"] is str
        assert types["is_active"] is bool
        assert types["oauth_accounts"] is dict

    def test_user_first_name_required(self) -> None:
        """first_name should be required."""
        info = User.__pattern_field_info__["first_name"]
        assert info["required"] is True
        assert info["nullable"] is False

    def test_user_last_name_required(self) -> None:
        """last_name should be required."""
        info = User.__pattern_field_info__["last_name"]
        assert info["required"] is True
        assert info["nullable"] is False

    def test_user_password_hash_nullable(self) -> None:
        """password_hash should be nullable (for OAuth-only users)."""
        info = User.__pattern_field_info__["password_hash"]
        assert info["nullable"] is True

    def test_user_is_active_defaults_true(self) -> None:
        """is_active should default to True."""
        info = User.__pattern_field_info__["is_active"]
        assert info["default"] is True

    def test_user_oauth_accounts_defaults_empty(self) -> None:
        """oauth_accounts should default to empty dict."""
        info = User.__pattern_field_info__["oauth_accounts"]
        # default=dict means the default is the dict callable
        assert info["default"] is dict


@pytest.mark.unit
class TestUserInitialization:
    """Test User initialization behavior."""

    def test_user_auto_generates_display_name(self) -> None:
        """User should auto-generate display_name from first/last name."""
        user = User(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
        )
        assert user.display_name == "John Doe"

    def test_user_respects_explicit_display_name(self) -> None:
        """User should use explicit display_name if provided."""
        user = User(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            display_name="Johnny",
        )
        assert user.display_name == "Johnny"

    def test_user_full_name_property(self) -> None:
        """User full_name property should return formatted name."""
        user = User(
            first_name="Jane",
            last_name="Smith",
            email="jane@example.com",
        )
        assert user.full_name == "Jane Smith"

    def test_user_actor_type_defaults_to_user(self) -> None:
        """User actor_type should default to 'user'."""
        user = User(
            first_name="Test",
            last_name="User",
            email="test@example.com",
        )
        assert user.actor_type == "user"

    def test_user_is_active_defaults_true(self) -> None:
        """User is_active should default to True."""
        user = User(
            first_name="Test",
            last_name="User",
            email="test@example.com",
        )
        assert user.is_active is True

    def test_user_oauth_accounts_defaults_empty(self) -> None:
        """User oauth_accounts should default to empty dict."""
        user = User(
            first_name="Test",
            last_name="User",
            email="test@example.com",
        )
        assert user.oauth_accounts == {}

    def test_user_password_hash_can_be_none(self) -> None:
        """User password_hash can be None (OAuth-only users)."""
        user = User(
            first_name="OAuth",
            last_name="User",
            email="oauth@example.com",
            password_hash=None,
        )
        assert user.password_hash is None

    def test_user_password_hash_can_be_set(self) -> None:
        """User password_hash can be set."""
        user = User(
            first_name="Password",
            last_name="User",
            email="password@example.com",
            password_hash="hashed_password_value",
        )
        assert user.password_hash == "hashed_password_value"
