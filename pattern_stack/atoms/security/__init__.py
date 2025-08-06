"""Security primitives for authentication and authorization."""

from pattern_stack.atoms.security.hashing import (
    get_password_hash,
    validate_password_against_policy,
    validate_password_strength,
    verify_password,
)
from pattern_stack.atoms.security.jwt import (
    create_access_token,
    create_refresh_token,
    create_reset_token,
    create_verification_token,
    decode_token,
    validate_token,
)
from pattern_stack.atoms.security.permissions import (
    check_permissions,
    require_permission,
    require_role,
)
from pattern_stack.atoms.security.utils import (
    generate_otp,
    generate_token,
    rate_limit_check,
    sanitize_input,
)

__all__ = [
    "check_permissions",
    # JWT
    "create_access_token",
    "create_refresh_token",
    "create_reset_token",
    "create_verification_token",
    "decode_token",
    "generate_otp",
    # Utils
    "generate_token",
    # Hashing
    "get_password_hash",
    "rate_limit_check",
    # Permissions
    "require_permission",
    "require_role",
    "sanitize_input",
    "validate_password_against_policy",
    "validate_password_strength",
    "validate_token",
    "verify_password",
]
