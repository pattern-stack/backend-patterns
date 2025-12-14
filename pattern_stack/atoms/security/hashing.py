"""Password hashing and validation utilities.

Uses bcrypt directly instead of passlib (which is unmaintained since 2020).

Supported Algorithms:
    - bcrypt (default): Battle-tested, widely supported. 72-byte password limit.
    - scrypt: Memory-hard, good for high-security applications.
    - argon2: Not yet implemented. Requires argon2-cffi package.

Algorithm Recommendations:
    - bcrypt: Good default choice, excellent library support, fast enough for
      most applications. Use bcrypt_rounds=12+ for production.
    - scrypt: Better memory-hardness than bcrypt, built into Python stdlib.
      Good choice when you need stronger resistance to GPU/ASIC attacks.
    - argon2: Recommended by OWASP as the preferred algorithm for new systems.
      Will be supported in a future release when argon2-cffi is added as a
      dependency. Migration path: existing bcrypt/scrypt hashes will continue
      to verify correctly alongside new argon2 hashes.

bcrypt version prefixes:
    - $2a$ - Original bcrypt (has rare security edge case with non-ASCII)
    - $2b$ - Fixed bcrypt implementation (recommended, what Python bcrypt uses)
    - $2x$ - Compatibility mode for buggy PHP implementations
    - $2y$ - PHP's bcrypt implementation

Note: bcrypt truncates passwords to 72 bytes. Longer passwords are accepted
but only the first 72 bytes are used in the hash. This is a known limitation
of the algorithm and is generally acceptable for reasonable password lengths.

Error Handling:
    verify_password() returns False for any verification failure, including
    malformed hashes, invalid base64, or unknown formats. This is intentional
    to avoid leaking information about why verification failed (security best
    practice). Enable DEBUG logging for troubleshooting hash verification issues.
"""

import base64
import hashlib
import hmac
import logging
import os
import re
from typing import Any

import bcrypt

from pattern_stack.atoms.config.auth import get_cached_auth_config

logger = logging.getLogger(__name__)


def get_password_hash(password: str) -> str:
    """
    Hash a password using the configured algorithm.

    Args:
        password: Plain text password to hash

    Returns:
        Hashed password string

    Performance:
        Target: <200ms per operation
    """
    config = get_cached_auth_config().password

    if config.hash_algorithm == "bcrypt":
        salt = bcrypt.gensalt(rounds=config.bcrypt_rounds)
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")

    if config.hash_algorithm == "argon2":
        # Argon2 requires argon2-cffi package
        raise NotImplementedError(
            "Argon2 requires argon2-cffi package. Use bcrypt or scrypt instead."
        )

    # scrypt
    salt = os.urandom(16)
    # Use Python's built-in scrypt with configured parameters
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=config.scrypt_n,
        r=config.scrypt_r,
        p=config.scrypt_p,
        dklen=config.scrypt_dklen,
    )
    # Format: $scrypt$n$r$p$dklen$salt$hash (base64 encoded, params embedded)
    salt_b64 = base64.b64encode(salt).decode("utf-8")
    hash_b64 = base64.b64encode(derived).decode("utf-8")
    return f"$scrypt${config.scrypt_n}${config.scrypt_r}${config.scrypt_p}${config.scrypt_dklen}${salt_b64}${hash_b64}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Hashed password to compare against

    Returns:
        True if password matches, False otherwise
    """
    # Detect hash type by prefix
    if hashed_password.startswith("$2"):
        # bcrypt hash (starts with $2a$, $2b$, $2x$, or $2y$)
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"), hashed_password.encode("utf-8")
            )
        except (ValueError, TypeError) as e:
            logger.debug("bcrypt verification failed: %s", e)
            return False

    elif hashed_password.startswith("$scrypt$"):
        # scrypt hash - supports both new format (with params) and legacy format
        try:
            parts = hashed_password.split("$")
            if len(parts) == 8:
                # New format: $scrypt$n$r$p$dklen$salt$hash
                n = int(parts[2])
                r = int(parts[3])
                p = int(parts[4])
                dklen = int(parts[5])
                salt = base64.b64decode(parts[6])
                stored_hash = base64.b64decode(parts[7])
            elif len(parts) == 4:
                # Legacy format: $scrypt$salt$hash (uses default params)
                n, r, p, dklen = 2**14, 8, 1, 64
                salt = base64.b64decode(parts[2])
                stored_hash = base64.b64decode(parts[3])
            else:
                logger.debug(
                    "scrypt hash has invalid format: expected 4 or 8 parts, got %d",
                    len(parts),
                )
                return False

            derived = hashlib.scrypt(
                plain_password.encode("utf-8"),
                salt=salt,
                n=n,
                r=r,
                p=p,
                dklen=dklen,
            )
            # Constant-time comparison
            return hmac.compare_digest(derived, stored_hash)
        except (ValueError, TypeError) as e:
            logger.debug("scrypt verification failed: %s", e)
            return False

    else:
        # Unknown hash format
        logger.debug(
            "Unknown hash format: does not start with '$2' (bcrypt) or '$scrypt$'"
        )
        return False


def validate_password_strength(password: str) -> tuple[bool, list[str]]:
    """
    Validate password meets minimum strength requirements.

    Args:
        password: Password to validate

    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    config = get_cached_auth_config().password
    errors = []

    # Check length
    if len(password) < config.min_length:
        errors.append(f"Password must be at least {config.min_length} characters long")
    if len(password) > config.max_length:
        errors.append(f"Password must be at most {config.max_length} characters long")

    # Check character requirements
    if config.require_uppercase and not re.search(r"[A-Z]", password):
        errors.append("Password must contain at least one uppercase letter")

    if config.require_lowercase and not re.search(r"[a-z]", password):
        errors.append("Password must contain at least one lowercase letter")

    if config.require_digits and not re.search(r"\d", password):
        errors.append("Password must contain at least one digit")

    if config.require_symbols and not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        errors.append("Password must contain at least one special character")

    # Check against forbidden passwords
    if password.lower() in config.forbidden_passwords:
        errors.append("This password is not allowed")

    return len(errors) == 0, errors


def validate_password_against_policy(
    password: str,
    user_data: dict[str, Any] | None = None,
    previous_passwords: list[str] | None = None,
) -> tuple[bool, list[str]]:
    """
    Validate password against comprehensive policy including user context.

    Args:
        password: Password to validate
        user_data: Optional user data to check password doesn't contain user info
        previous_passwords: Optional list of previous password hashes

    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    # Start with basic strength validation
    _is_valid, errors = validate_password_strength(password)

    config = get_cached_auth_config().password

    # Check against user data if provided
    if user_data:
        password_lower = password.lower()

        # Check if password contains username
        if (
            user_data.get("username")
            and user_data["username"].lower() in password_lower
        ):
            errors.append("Password cannot contain your username")

        # Check if password contains email
        if user_data.get("email"):
            email_prefix = user_data["email"].split("@")[0].lower()
            if email_prefix in password_lower:
                errors.append("Password cannot contain your email address")

        # Check if password contains name
        if user_data.get("full_name"):
            name_parts = user_data["full_name"].lower().split()
            for part in name_parts:
                if len(part) > 2 and part in password_lower:
                    errors.append("Password cannot contain your name")
                    break

    # Check against password history if provided
    if previous_passwords and config.remember_password_history > 0:
        # Use the configured check limit for performance
        auth_config = get_cached_auth_config()
        check_limit = min(
            config.remember_password_history,
            auth_config.limits.password_history_check_limit,
        )

        for old_hash in previous_passwords[:check_limit]:
            if verify_password(password, old_hash):
                errors.append(
                    f"Password cannot be the same as your last "
                    f"{config.remember_password_history} passwords"
                )
                break

    return len(errors) == 0, errors
