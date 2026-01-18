"""Tests for config encryption utilities."""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from pattern_stack.atoms.integrations.encryption import (
    ConfigEncryptionError,
    decrypt_config,
    encrypt_config,
    generate_key,
    rotate_key,
)


class TestGenerateKey:
    """Tests for generate_key function."""

    def test_generates_bytes(self):
        """Key is returned as bytes."""
        key = generate_key()
        assert isinstance(key, bytes)

    def test_generates_valid_fernet_key(self):
        """Key has correct length for Fernet (32 bytes base64 encoded = 44 chars)."""
        key = generate_key()
        assert len(key) == 44

    def test_generates_unique_keys(self):
        """Each call generates a unique key."""
        key1 = generate_key()
        key2 = generate_key()
        key3 = generate_key()

        assert key1 != key2
        assert key2 != key3
        assert key1 != key3


class TestEncryptDecryptRoundTrip:
    """Tests for encrypt_config and decrypt_config round-trip."""

    @pytest.fixture
    def key(self):
        """Generate a key for testing."""
        return generate_key()

    def test_roundtrip_dict(self, key):
        """Can encrypt and decrypt a dict."""
        original = {"api_key": "secret123", "base_url": "https://api.example.com"}
        encrypted = encrypt_config(original, key)
        decrypted = decrypt_config(encrypted, key)

        assert decrypted == original

    def test_roundtrip_nested_dict(self, key):
        """Can encrypt and decrypt nested structures."""
        original = {
            "credentials": {
                "api_key": "secret",
                "api_secret": "more_secret",
            },
            "settings": {
                "timeout": 30,
                "retries": 3,
            },
        }
        encrypted = encrypt_config(original, key)
        decrypted = decrypt_config(encrypted, key)

        assert decrypted == original

    def test_roundtrip_with_list(self, key):
        """Can encrypt and decrypt configs with lists."""
        original = {
            "endpoints": ["https://api1.com", "https://api2.com"],
            "enabled_features": ["sync", "webhooks"],
        }
        encrypted = encrypt_config(original, key)
        decrypted = decrypt_config(encrypted, key)

        assert decrypted == original

    def test_roundtrip_with_numbers(self, key):
        """Can encrypt and decrypt numeric values."""
        original = {
            "timeout": 30,
            "rate_limit": 1.5,
            "max_retries": 5,
        }
        encrypted = encrypt_config(original, key)
        decrypted = decrypt_config(encrypted, key)

        assert decrypted == original

    def test_roundtrip_with_boolean_and_none(self, key):
        """Can encrypt and decrypt boolean and None values."""
        original = {
            "enabled": True,
            "debug": False,
            "optional_field": None,
        }
        encrypted = encrypt_config(original, key)
        decrypted = decrypt_config(encrypted, key)

        assert decrypted == original

    def test_roundtrip_empty_dict(self, key):
        """Can encrypt and decrypt empty dict."""
        original = {}
        encrypted = encrypt_config(original, key)
        decrypted = decrypt_config(encrypted, key)

        assert decrypted == original

    def test_roundtrip_dataclass_like_dict(self, key):
        """Can encrypt and decrypt config that looks like a dataclass."""
        # Simulating what a dataclass would look like when converted to dict
        original = {
            "api_key": "lin_api_xxx",
            "webhook_secret": "whsec_xxx",
            "base_url": "https://api.linear.app",
            "timeout_seconds": 30,
        }
        encrypted = encrypt_config(original, key)
        decrypted = decrypt_config(encrypted, key)

        assert decrypted == original

    def test_encrypted_data_is_different_from_original(self, key):
        """Encrypted data should not contain plain text."""
        original = {"api_key": "my_secret_api_key"}
        encrypted = encrypt_config(original, key)

        # Encrypted should be bytes
        assert isinstance(encrypted, bytes)
        # Should not contain the plain text secret
        assert b"my_secret_api_key" not in encrypted

    def test_same_input_produces_different_ciphertext(self, key):
        """Same input should produce different ciphertext (IV is random)."""
        original = {"api_key": "secret"}
        encrypted1 = encrypt_config(original, key)
        encrypted2 = encrypt_config(original, key)

        # Same plaintext encrypts to different ciphertext
        assert encrypted1 != encrypted2

        # But both decrypt to the same value
        assert decrypt_config(encrypted1, key) == decrypt_config(encrypted2, key)


class TestEncryptConfigErrors:
    """Tests for encrypt_config error handling."""

    @pytest.fixture
    def key(self):
        return generate_key()

    def test_handles_non_serializable_object(self, key):
        """Raises error for non-JSON-serializable objects."""

        # Custom class that can't be serialized
        class CustomObject:
            pass

        # But actually, encrypt_config uses default=str, so it converts to string
        # Let's verify that behavior
        original = {"obj": CustomObject()}
        encrypted = encrypt_config(original, key)
        decrypted = decrypt_config(encrypted, key)

        # The object was converted to string
        assert "CustomObject" in decrypted["obj"]


class TestDecryptConfigErrors:
    """Tests for decrypt_config error handling."""

    def test_wrong_key_raises_error(self):
        """Decrypting with wrong key raises ConfigEncryptionError."""
        key1 = generate_key()
        key2 = generate_key()

        original = {"api_key": "secret"}
        encrypted = encrypt_config(original, key1)

        with pytest.raises(ConfigEncryptionError, match="invalid key or corrupted"):
            decrypt_config(encrypted, key2)

    def test_corrupted_data_raises_error(self):
        """Decrypting corrupted data raises ConfigEncryptionError."""
        key = generate_key()

        corrupted = b"this is not valid encrypted data"

        with pytest.raises(ConfigEncryptionError, match="invalid key or corrupted"):
            decrypt_config(corrupted, key)

    def test_tampered_data_raises_error(self):
        """Decrypting tampered data raises ConfigEncryptionError."""
        key = generate_key()

        original = {"api_key": "secret"}
        encrypted = encrypt_config(original, key)

        # Tamper with the ciphertext
        tampered = encrypted[:-5] + b"xxxxx"

        with pytest.raises(ConfigEncryptionError, match="invalid key or corrupted"):
            decrypt_config(tampered, key)


class TestSpecialTypes:
    """Tests for handling special Python types."""

    @pytest.fixture
    def key(self):
        return generate_key()

    def test_datetime_serialized_as_string(self, key):
        """datetime objects are serialized to string."""
        now = datetime.now(UTC)
        original = {"created_at": now}

        encrypted = encrypt_config(original, key)
        decrypted = decrypt_config(encrypted, key)

        # datetime is converted to ISO string
        assert isinstance(decrypted["created_at"], str)

    def test_decimal_serialized_as_string(self, key):
        """Decimal objects are serialized to string."""
        original = {"rate": Decimal("0.05")}

        encrypted = encrypt_config(original, key)
        decrypted = decrypt_config(encrypted, key)

        # Decimal is converted to string
        assert decrypted["rate"] == "0.05"

    def test_dataclass_can_be_serialized(self, key):
        """Dataclass instances can be serialized via asdict."""
        from dataclasses import asdict

        @dataclass
        class AdapterConfig:
            api_key: str
            base_url: str = "https://api.example.com"

        config = AdapterConfig(api_key="secret")
        original = asdict(config)

        encrypted = encrypt_config(original, key)
        decrypted = decrypt_config(encrypted, key)

        assert decrypted == {"api_key": "secret", "base_url": "https://api.example.com"}


class TestKeyRotation:
    """Tests for key rotation functionality."""

    def test_rotate_key_basic(self):
        """Can rotate config to new key."""
        old_key = generate_key()
        new_key = generate_key()
        config = {"api_key": "secret", "token": "xyz"}

        encrypted = encrypt_config(config, old_key)
        rotated = rotate_key(encrypted, old_key, new_key)

        # New key works
        decrypted = decrypt_config(rotated, new_key)
        assert decrypted == config

    def test_rotate_key_old_key_fails(self):
        """Old key cannot decrypt rotated config."""
        old_key = generate_key()
        new_key = generate_key()
        config = {"api_key": "secret"}

        encrypted = encrypt_config(config, old_key)
        rotated = rotate_key(encrypted, old_key, new_key)

        # Old key fails
        with pytest.raises(ConfigEncryptionError):
            decrypt_config(rotated, old_key)

    def test_rotate_key_invalid_old_key_fails(self):
        """Rotation fails if old key is wrong."""
        real_key = generate_key()
        wrong_key = generate_key()
        new_key = generate_key()
        config = {"api_key": "secret"}

        encrypted = encrypt_config(config, real_key)

        with pytest.raises(ConfigEncryptionError):
            rotate_key(encrypted, wrong_key, new_key)

    def test_rotate_key_preserves_data_types(self):
        """Rotation preserves all JSON data types."""
        old_key = generate_key()
        new_key = generate_key()
        config = {
            "string": "value",
            "number": 42,
            "float": 3.14,
            "bool": True,
            "null": None,
            "list": [1, 2, 3],
            "nested": {"a": {"b": "c"}},
        }

        encrypted = encrypt_config(config, old_key)
        rotated = rotate_key(encrypted, old_key, new_key)
        decrypted = decrypt_config(rotated, new_key)

        assert decrypted == config

    def test_rotate_key_produces_different_ciphertext(self):
        """Rotated config has different ciphertext than original."""
        old_key = generate_key()
        new_key = generate_key()
        config = {"api_key": "secret"}

        encrypted = encrypt_config(config, old_key)
        rotated = rotate_key(encrypted, old_key, new_key)

        # Different ciphertext
        assert encrypted != rotated

    def test_rotate_key_multiple_times(self):
        """Can rotate key multiple times."""
        key1 = generate_key()
        key2 = generate_key()
        key3 = generate_key()
        config = {"api_key": "secret", "data": [1, 2, 3]}

        # Initial encryption
        encrypted1 = encrypt_config(config, key1)

        # First rotation
        encrypted2 = rotate_key(encrypted1, key1, key2)
        assert decrypt_config(encrypted2, key2) == config

        # Second rotation
        encrypted3 = rotate_key(encrypted2, key2, key3)
        assert decrypt_config(encrypted3, key3) == config

        # Original keys no longer work
        with pytest.raises(ConfigEncryptionError):
            decrypt_config(encrypted3, key1)
        with pytest.raises(ConfigEncryptionError):
            decrypt_config(encrypted3, key2)
