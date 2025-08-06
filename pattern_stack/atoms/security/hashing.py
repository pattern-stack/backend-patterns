"""Password hashing and validation utilities."""

import re
from typing import Any

from passlib.context import CryptContext

from pattern_stack.atoms.config.auth import get_cached_auth_config

# Initialize password context once at module level
_pwd_context: CryptContext | None = None


def _get_password_context() -> CryptContext:
    """Get configured password context, creating it if needed."""
    global _pwd_context
    
    if _pwd_context is None:
        config = get_cached_auth_config().password
        
        # Configure context based on algorithm
        if config.hash_algorithm == "bcrypt":
            _pwd_context = CryptContext(
                schemes=["bcrypt"], 
                deprecated="auto",
                bcrypt__rounds=config.bcrypt_rounds
            )
        elif config.hash_algorithm == "argon2":
            _pwd_context = CryptContext(
                schemes=["argon2"], 
                deprecated="auto",
                argon2__time_cost=config.argon2_time_cost,
                argon2__memory_cost=config.argon2_memory_cost,
                argon2__parallelism=config.argon2_parallelism,
            )
        elif config.hash_algorithm == "scrypt":
            _pwd_context = CryptContext(schemes=["scrypt"], deprecated="auto")
        else:
            # Default to bcrypt
            _pwd_context = CryptContext(
                schemes=["bcrypt"], 
                deprecated="auto",
                bcrypt__rounds=config.bcrypt_rounds
            )
    
    return _pwd_context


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
    pwd_context = _get_password_context()
    hashed: str = pwd_context.hash(password)
    return hashed


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Hashed password to compare against

    Returns:
        True if password matches, False otherwise
    """
    pwd_context = _get_password_context()
    result: bool = pwd_context.verify(plain_password, hashed_password)
    return result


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
    is_valid, errors = validate_password_strength(password)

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
        for old_hash in previous_passwords[: config.remember_password_history]:
            if verify_password(password, old_hash):
                errors.append(
                    f"Password cannot be the same as your last "
                    f"{config.remember_password_history} passwords"
                )
                break

    return len(errors) == 0, errors
