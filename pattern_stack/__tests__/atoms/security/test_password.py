"""Tests for password hashing and validation utilities."""

from unittest.mock import MagicMock, patch

import pytest

from pattern_stack.atoms.security.hashing import (
    get_password_hash,
    validate_password_against_policy,
    validate_password_strength,
    verify_password,
)


class TestPasswordHashing:
    """Test password hashing and verification."""

    @patch("pattern_stack.atoms.security.hashing.get_cached_auth_config")
    def test_get_password_hash_with_argon2_raises(self, mock_config):
        """Test that argon2 algorithm raises NotImplementedError."""
        mock_password_config = MagicMock()
        mock_password_config.hash_algorithm = "argon2"

        mock_config.return_value.password = mock_password_config

        with pytest.raises(NotImplementedError, match="Argon2 requires argon2-cffi"):
            get_password_hash("test_password")

    @patch("pattern_stack.atoms.security.hashing.get_cached_auth_config")
    def test_get_password_hash_with_scrypt(self, mock_config):
        """Test password hashing with scrypt algorithm."""
        mock_password_config = MagicMock()
        mock_password_config.hash_algorithm = "scrypt"
        mock_password_config.scrypt_n = 2**14
        mock_password_config.scrypt_r = 8
        mock_password_config.scrypt_p = 1
        mock_password_config.scrypt_dklen = 64

        mock_config.return_value.password = mock_password_config

        password = "test_password_123"
        hashed = get_password_hash(password)

        # Verify new scrypt hash format includes parameters
        assert hashed.startswith("$scrypt$")
        parts = hashed.split("$")
        assert len(parts) == 8  # Empty, "scrypt", n, r, p, dklen, salt, hash

        # Verify round-trip works
        assert verify_password(password, hashed)
        assert not verify_password("wrong_password", hashed)

    def test_verify_password_unknown_format_returns_false(self):
        """Test that unknown hash formats return False."""
        assert verify_password("password", "unknown_hash_format") is False
        assert verify_password("password", "$unknown$hash") is False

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

    def test_verify_password_malformed_scrypt_wrong_parts(self):
        """Test that malformed scrypt hashes with wrong number of parts return False."""
        # Too few parts
        assert verify_password("password", "$scrypt$") is False
        assert verify_password("password", "$scrypt$salt") is False
        assert verify_password("password", "$scrypt$16384$8") is False
        # 5 parts (missing some params)
        assert verify_password("password", "$scrypt$16384$8$1$salt") is False

    def test_verify_password_malformed_scrypt_non_integer_params(self):
        """Test that scrypt hashes with non-integer params return False."""
        import base64

        salt_b64 = base64.b64encode(b"0123456789abcdef").decode()
        hash_b64 = base64.b64encode(b"x" * 64).decode()

        # Non-integer n parameter
        assert (
            verify_password(
                "password", f"$scrypt$not_a_number$8$1$64${salt_b64}${hash_b64}"
            )
            is False
        )
        # Non-integer r parameter
        assert (
            verify_password("password", f"$scrypt$16384$abc$1$64${salt_b64}${hash_b64}")
            is False
        )

    def test_verify_password_malformed_scrypt_invalid_base64(self):
        """Test that scrypt hashes with invalid base64 return False."""
        # Invalid base64 in salt (new format)
        assert (
            verify_password("password", "$scrypt$16384$8$1$64$!!!invalid!!$validhash==")
            is False
        )
        # Invalid base64 in hash (legacy format)
        assert (
            verify_password("password", "$scrypt$dmFsaWRzYWx0$!!!invalid!!!") is False
        )

    def test_verify_password_bcrypt_long_password_72_byte_limit(self):
        """Test bcrypt's 72-byte password truncation behavior.

        bcrypt only uses the first 72 bytes of a password. Passwords that share
        the same first 72 bytes will hash to the same value.
        """
        # Create a password exactly 72 bytes
        base_password = "A" * 72

        # Create longer passwords with same first 72 bytes
        password_73_bytes = base_password + "B"
        password_100_bytes = base_password + "C" * 28

        # Hash the base password
        hashed = get_password_hash(base_password)

        # Due to bcrypt's 72-byte limit, all these should verify as True
        assert verify_password(base_password, hashed) is True
        assert verify_password(password_73_bytes, hashed) is True
        assert verify_password(password_100_bytes, hashed) is True

        # But a password with different first 72 bytes should not match
        different_password = "B" * 72
        assert verify_password(different_password, hashed) is False

    def test_verify_password_scrypt_legacy_format(self):
        """Test that legacy scrypt format (without embedded params) still works."""
        import base64

        # Manually create a legacy format hash
        password = "test_password"
        salt = b"0123456789abcdef"
        import hashlib

        derived = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=2**14,
            r=8,
            p=1,
            dklen=64,
        )
        salt_b64 = base64.b64encode(salt).decode("utf-8")
        hash_b64 = base64.b64encode(derived).decode("utf-8")
        legacy_hash = f"$scrypt${salt_b64}${hash_b64}"

        # Should verify correctly with legacy format
        assert verify_password(password, legacy_hash) is True
        assert verify_password("wrong_password", legacy_hash) is False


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
