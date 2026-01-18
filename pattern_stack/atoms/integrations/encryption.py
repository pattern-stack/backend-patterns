"""Encryption utilities for storing sensitive adapter configurations.

Provides simple encryption/decryption helpers using Fernet symmetric encryption
from the cryptography package. Used to securely store adapter configs (API keys,
tokens, etc.) in the Connection.config_encrypted field.

Example:
    >>> from pattern_stack.atoms.integrations.encryption import (
    ...     generate_key,
    ...     encrypt_config,
    ...     decrypt_config,
    ... )
    >>>
    >>> # Generate a key (store this securely!)
    >>> key = generate_key()
    >>>
    >>> # Encrypt adapter config
    >>> config = {"api_key": "lin_api_xxx", "webhook_secret": "secret"}
    >>> encrypted = encrypt_config(config, key)
    >>>
    >>> # Decrypt when needed
    >>> decrypted = decrypt_config(encrypted, key)
    >>> assert decrypted == config

Security Notes:
    - Keys should be stored securely (e.g., environment variables, secret manager)
    - Keys should be rotated periodically
    - Never log or expose decrypted configs
    - Fernet uses AES-128-CBC with HMAC-SHA256 for authentication
"""

from __future__ import annotations

import json
from typing import Any

from cryptography.fernet import Fernet, InvalidToken


class ConfigEncryptionError(Exception):
    """Raised when config encryption/decryption fails."""


def generate_key() -> bytes:
    """Generate a new Fernet encryption key.

    Returns a URL-safe base64-encoded 32-byte key suitable for
    Fernet symmetric encryption.

    Returns:
        32-byte encryption key as bytes

    Example:
        >>> key = generate_key()
        >>> len(key)
        44  # Base64 encoded
        >>> isinstance(key, bytes)
        True
    """
    return Fernet.generate_key()


def encrypt_config(config: Any, key: bytes) -> bytes:
    """Encrypt adapter configuration for storage.

    Serializes the config to JSON, then encrypts it using Fernet.
    The result is safe to store in a database.

    Args:
        config: Any JSON-serializable configuration (dict, dataclass, etc.)
            Typically contains API keys, tokens, and other sensitive data.
        key: Fernet encryption key (from generate_key())

    Returns:
        Encrypted config as bytes, suitable for database storage

    Raises:
        ConfigEncryptionError: If serialization or encryption fails

    Example:
        >>> key = generate_key()
        >>> config = {"api_key": "secret", "base_url": "https://api.example.com"}
        >>> encrypted = encrypt_config(config, key)
        >>> isinstance(encrypted, bytes)
        True
    """
    try:
        fernet = Fernet(key)
        # Serialize to JSON, handling common types
        json_bytes = json.dumps(config, default=str).encode("utf-8")
        return fernet.encrypt(json_bytes)
    except (TypeError, ValueError) as e:
        raise ConfigEncryptionError(f"Failed to serialize config: {e}") from e
    except Exception as e:
        raise ConfigEncryptionError(f"Failed to encrypt config: {e}") from e


def decrypt_config(encrypted: bytes, key: bytes) -> Any:
    """Decrypt adapter configuration for use.

    Decrypts the config using Fernet, then deserializes from JSON.
    Returns the original configuration object.

    Args:
        encrypted: Encrypted config bytes (from encrypt_config())
        key: Fernet encryption key (must match the key used to encrypt)

    Returns:
        Decrypted configuration (typically a dict)

    Raises:
        ConfigEncryptionError: If decryption or deserialization fails
            This includes invalid keys, tampered data, or corrupt configs.

    Example:
        >>> key = generate_key()
        >>> original = {"api_key": "secret"}
        >>> encrypted = encrypt_config(original, key)
        >>> decrypted = decrypt_config(encrypted, key)
        >>> decrypted == original
        True
    """
    try:
        fernet = Fernet(key)
        json_bytes = fernet.decrypt(encrypted)
        return json.loads(json_bytes.decode("utf-8"))
    except InvalidToken as e:
        raise ConfigEncryptionError(
            "Failed to decrypt config: invalid key or corrupted data"
        ) from e
    except json.JSONDecodeError as e:
        raise ConfigEncryptionError(f"Failed to deserialize config: {e}") from e
    except Exception as e:
        raise ConfigEncryptionError(f"Failed to decrypt config: {e}") from e


def rotate_key(encrypted: bytes, old_key: bytes, new_key: bytes) -> bytes:
    """Re-encrypt config with a new key for key rotation.

    Used during key rotation to migrate existing encrypted configs
    to a new encryption key without exposing plaintext in application code.

    Args:
        encrypted: Config encrypted with old_key
        old_key: Current encryption key
        new_key: New encryption key to use

    Returns:
        Config re-encrypted with new_key

    Raises:
        ConfigEncryptionError: If decryption with old_key fails
            or encryption with new_key fails

    Example:
        >>> old_key = generate_key()
        >>> new_key = generate_key()
        >>> config = {"api_key": "secret"}
        >>> encrypted = encrypt_config(config, old_key)
        >>>
        >>> # Rotate to new key
        >>> rotated = rotate_key(encrypted, old_key, new_key)
        >>>
        >>> # Old key no longer works
        >>> decrypt_config(rotated, old_key)  # Raises ConfigEncryptionError
        >>>
        >>> # New key works
        >>> decrypt_config(rotated, new_key)  # Returns {"api_key": "secret"}

    Security Notes:
        - Perform rotation in a transaction to ensure atomicity
        - Update all connections in a single migration
        - Securely destroy old key after migration completes
        - Consider using key versioning for gradual rollout
    """
    # Decrypt with old key
    config = decrypt_config(encrypted, old_key)
    # Re-encrypt with new key
    return encrypt_config(config, new_key)


__all__ = [
    "ConfigEncryptionError",
    "decrypt_config",
    "encrypt_config",
    "generate_key",
    "rotate_key",
]
