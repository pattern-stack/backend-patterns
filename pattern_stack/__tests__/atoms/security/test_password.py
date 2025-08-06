"""Tests for password hashing and validation utilities."""

from unittest.mock import MagicMock, patch

from pattern_stack.atoms.security.hashing import (
    get_password_hash,
    validate_password_against_policy,
    validate_password_strength,
    verify_password,
)


class TestPasswordHashing:
    """Test password hashing and verification."""

    @patch("pattern_stack.atoms.security.hashing.CryptContext")
    @patch("pattern_stack.atoms.security.hashing.get_cached_auth_config")
    @patch("pattern_stack.atoms.security.hashing._pwd_context", None)  # Reset global
    def test_get_password_hash_with_argon2(self, mock_config, mock_crypt_context):
        """Test password hashing with Argon2 algorithm."""
        mock_password_config = MagicMock()
        mock_password_config.hash_algorithm = "argon2"
        mock_password_config.argon2_time_cost = 2
        mock_password_config.argon2_memory_cost = 65536
        mock_password_config.argon2_parallelism = 1
        mock_password_config.bcrypt_rounds = 12

        mock_config.return_value.password = mock_password_config
        
        # Mock the CryptContext instance
        mock_ctx_instance = MagicMock()
        mock_ctx_instance.hash.return_value = "$argon2$hashed"
        mock_crypt_context.return_value = mock_ctx_instance

        password = "test_password_123"
        hashed = get_password_hash(password)
        
        # Verify CryptContext was created with argon2 settings
        mock_crypt_context.assert_called_once_with(
            schemes=["argon2"],
            deprecated="auto",
            argon2__time_cost=2,
            argon2__memory_cost=65536,
            argon2__parallelism=1,
        )
        mock_ctx_instance.hash.assert_called_once_with(password)
        assert hashed == "$argon2$hashed"

    @patch("pattern_stack.atoms.security.hashing.CryptContext")
    @patch("pattern_stack.atoms.security.hashing.get_cached_auth_config")
    @patch("pattern_stack.atoms.security.hashing._pwd_context", None)  # Reset global
    def test_get_password_hash_with_scrypt(self, mock_config, mock_crypt_context):
        """Test password hashing with scrypt algorithm."""
        mock_password_config = MagicMock()
        mock_password_config.hash_algorithm = "scrypt"
        mock_password_config.bcrypt_rounds = 12

        mock_config.return_value.password = mock_password_config
        
        # Mock the CryptContext instance
        mock_ctx_instance = MagicMock()
        mock_ctx_instance.hash.return_value = "$scrypt$hashed"
        mock_crypt_context.return_value = mock_ctx_instance

        password = "test_password_123"
        hashed = get_password_hash(password)
        
        # Verify CryptContext was created with scrypt settings
        mock_crypt_context.assert_called_once_with(
            schemes=["scrypt"],
            deprecated="auto"
        )
        mock_ctx_instance.hash.assert_called_once_with(password)
        assert hashed == "$scrypt$hashed"

    def test_get_password_hash_returns_hash(self):
        """Test that password hashing returns a hash string."""
        password = "test_password_123"

        hashed = get_password_hash(password)

        assert isinstance(hashed, str)
        assert len(hashed) > 0
        assert hashed != password  # Hash should be different from original

    def test_get_password_hash_different_passwords_different_hashes(self):
        """Test that different passwords produce different hashes."""
        password1 = "password1"
        password2 = "password2"

        hash1 = get_password_hash(password1)
        hash2 = get_password_hash(password2)

        assert hash1 != hash2

    def test_get_password_hash_same_password_different_hashes(self):
        """Test that same password produces different hashes (salt)."""
        password = "same_password"

        hash1 = get_password_hash(password)
        hash2 = get_password_hash(password)

        # bcrypt uses salt, so same password should produce different hashes
        assert hash1 != hash2

    def test_verify_password_correct_password(self):
        """Test password verification with correct password."""
        password = "correct_password_123"
        hashed = get_password_hash(password)

        result = verify_password(password, hashed)

        assert result is True

    def test_verify_password_incorrect_password(self):
        """Test password verification with incorrect password."""
        password = "correct_password"
        wrong_password = "wrong_password"
        hashed = get_password_hash(password)

        result = verify_password(wrong_password, hashed)

        assert result is False

    def test_verify_password_empty_password(self):
        """Test password verification with empty password."""
        password = "some_password"
        hashed = get_password_hash(password)

        result = verify_password("", hashed)

        assert result is False

    def test_round_trip_password_verification(self):
        """Test complete round trip: hash then verify."""
        passwords = [
            "simple",
            "complex_P@ssw0rd!",
            "unicode_password_café",
            "123456789",
            "special!@#$%^&*()_+-=[]{}|;:,.<>?",
        ]

        for password in passwords:
            hashed = get_password_hash(password)
            assert verify_password(password, hashed), f"Failed for password: {password}"
            assert not verify_password(password + "wrong", hashed), (
                f"False positive for: {password}"
            )

    def test_password_hash_bcrypt_format(self):
        """Test that password hash uses bcrypt format."""
        password = "test_password"
        hashed = get_password_hash(password)

        # bcrypt hashes start with $2b$ (or similar bcrypt identifiers)
        assert hashed.startswith(("$2a$", "$2b$", "$2x$", "$2y$"))

    def test_password_hash_length_consistency(self):
        """Test that bcrypt hashes have consistent format."""
        passwords = [
            "short",
            "medium_length_password",
            "very_long_password_" + "x" * 200,
        ]

        for password in passwords:
            hashed = get_password_hash(password)
            # bcrypt hashes should be 60 characters long
            assert len(hashed) == 60, f"Hash length incorrect for password: {password}"


class TestPasswordValidation:
    """Test password strength validation."""

    def test_validate_password_strength_valid(self):
        """Test validation of a strong password."""
        password = "StrongP@ssw0rd!"

        is_valid, errors = validate_password_strength(password)

        assert is_valid is True
        assert len(errors) == 0

    def test_validate_password_strength_too_short(self):
        """Test validation of password that's too short."""
        password = "Sh0rt!"

        is_valid, errors = validate_password_strength(password)

        assert is_valid is False
        assert any("at least" in error and "characters" in error for error in errors)

    def test_validate_password_strength_missing_uppercase(self):
        """Test validation of password missing uppercase."""
        password = "weakpassword123!"

        is_valid, errors = validate_password_strength(password)

        assert is_valid is False
        assert any("uppercase" in error for error in errors)

    def test_validate_password_strength_missing_lowercase(self):
        """Test validation of password missing lowercase."""
        password = "STRONGPASSWORD123!"

        is_valid, errors = validate_password_strength(password)

        assert is_valid is False
        assert any("lowercase" in error for error in errors)

    def test_validate_password_strength_missing_digit(self):
        """Test validation of password missing digit."""
        password = "StrongPassword!"

        is_valid, errors = validate_password_strength(password)

        assert is_valid is False
        assert any("digit" in error for error in errors)

    def test_validate_password_strength_missing_symbol(self):
        """Test validation of password missing symbol."""
        password = "StrongPassword123"

        is_valid, errors = validate_password_strength(password)

        assert is_valid is False
        assert any("special character" in error for error in errors)

    def test_validate_password_against_policy_with_user_data(self):
        """Test password validation against user data."""
        password = "john.doe@Example123!"
        user_data = {
            "username": "john.doe",
            "email": "john.doe@example.com",
            "full_name": "John Doe",
        }

        is_valid, errors = validate_password_against_policy(password, user_data)

        assert is_valid is False
        assert any("username" in error or "email" in error for error in errors)

    def test_validate_password_against_policy_contains_name(self):
        """Test password validation when it contains user's name."""
        password = "JohnSecureP@ss123"
        user_data = {
            "username": "jdoe",
            "email": "jdoe@example.com",
            "full_name": "John Doe",
        }

        is_valid, errors = validate_password_against_policy(password, user_data)

        assert is_valid is False
        assert any("name" in error for error in errors)

    def test_validate_password_against_policy_previous_passwords(self):
        """Test password validation against password history."""
        password = "OldPassword123!"
        old_hash = get_password_hash(password)
        previous_passwords = [old_hash]

        is_valid, errors = validate_password_against_policy(
            password, previous_passwords=previous_passwords
        )

        assert is_valid is False
        assert any("same as your last" in error for error in errors)

    def test_validate_password_against_policy_no_user_data(self):
        """Test password validation without user data."""
        password = "ValidP@ssw0rd!"

        is_valid, errors = validate_password_against_policy(password)

        assert is_valid is True
        assert len(errors) == 0

    def test_validate_password_multiple_errors(self):
        """Test password with multiple validation errors."""
        password = "weak"

        is_valid, errors = validate_password_strength(password)

        assert is_valid is False
        assert (
            len(errors) > 1
        )  # Should have multiple errors (length, uppercase, digit, symbol)

    @patch("pattern_stack.atoms.security.hashing.get_cached_auth_config")
    def test_validate_password_forbidden(self, mock_config):
        """Test validation against forbidden passwords."""
        mock_password_config = MagicMock()
        mock_password_config.min_length = 8
        mock_password_config.max_length = 128
        mock_password_config.require_uppercase = False
        mock_password_config.require_lowercase = False
        mock_password_config.require_digits = False
        mock_password_config.require_symbols = False
        mock_password_config.forbidden_passwords = {"password123", "admin", "12345678"}

        mock_config.return_value.password = mock_password_config

        # Test forbidden password
        is_valid, errors = validate_password_strength("password123")
        assert is_valid is False
        assert any("not allowed" in error for error in errors)

        # Test allowed password
        is_valid, errors = validate_password_strength("allowedpass")
        assert is_valid is True
        assert len(errors) == 0

    @patch("pattern_stack.atoms.security.hashing.get_cached_auth_config")
    def test_validate_password_no_lowercase_required(self, mock_config):
        """Test validation when lowercase is not required."""
        mock_password_config = MagicMock()
        mock_password_config.min_length = 8
        mock_password_config.max_length = 128
        mock_password_config.require_uppercase = True
        mock_password_config.require_lowercase = False  # Not required
        mock_password_config.require_digits = True
        mock_password_config.require_symbols = True
        mock_password_config.forbidden_passwords = set()

        mock_config.return_value.password = mock_password_config

        # Password without lowercase should be valid
        is_valid, errors = validate_password_strength("UPPERCASE123!")
        assert is_valid is True
        assert len(errors) == 0
