"""JWT token creation and validation utilities."""

import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from jwt.exceptions import (
    DecodeError,
    ExpiredSignatureError,
    ImmatureSignatureError,
    InvalidAudienceError,
    InvalidIssuerError,
    InvalidKeyError,
    InvalidSignatureError,
    InvalidTokenError,
)

from pattern_stack.atoms.config.auth import get_cached_auth_config

logger = logging.getLogger(__name__)


def create_access_token(
    subject: str,
    claims: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a JWT access token.

    Args:
        subject: Subject identifier (usually user ID)
        claims: Additional claims to include in the token
        expires_delta: Optional custom expiration time

    Returns:
        Encoded JWT token string

    Performance:
        Target: <10ms per operation
    """
    config = get_cached_auth_config().jwt

    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + config.get_access_token_timedelta()

    payload = {
        "sub": subject,
        "exp": expire,
        "type": "access",
    }

    # Add standard claims based on configuration
    if config.include_iat:
        payload["iat"] = datetime.now(UTC)

    if config.include_jti:
        payload["jti"] = str(uuid.uuid4())

    if config.include_nbf:
        payload["nbf"] = datetime.now(UTC)

    if config.issuer:
        payload["iss"] = config.issuer

    if config.audience:
        payload["aud"] = config.audience

    # Add custom claims
    if claims:
        payload.update(claims)

    return jwt.encode(payload, config.secret_key, algorithm=config.algorithm)


def create_refresh_token(
    subject: str,
    claims: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a JWT refresh token.

    Args:
        subject: Subject identifier (usually user ID)
        claims: Additional claims to include in the token
        expires_delta: Optional custom expiration time

    Returns:
        Encoded JWT refresh token string
    """
    config = get_cached_auth_config().jwt

    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + config.get_refresh_token_timedelta()

    payload = {
        "sub": subject,
        "exp": expire,
        "type": "refresh",
    }

    # Add standard claims
    if config.include_iat:
        payload["iat"] = datetime.now(UTC)

    if config.include_jti:
        payload["jti"] = str(uuid.uuid4())

    if config.include_nbf:
        payload["nbf"] = datetime.now(UTC)

    if config.issuer:
        payload["iss"] = config.issuer

    if config.audience:
        payload["aud"] = config.audience

    # Add custom claims
    if claims:
        payload.update(claims)

    return jwt.encode(payload, config.secret_key, algorithm=config.algorithm)


def decode_token(token: str) -> dict[str, Any] | None:
    """
    Decode and validate a JWT token.

    Args:
        token: JWT token string to decode

    Returns:
        Decoded token payload or None if invalid

    Performance:
        Target: <5ms per operation
    """
    config = get_cached_auth_config().jwt

    try:
        options = {}

        # Configure validation options
        if not config.verify_signature:
            options["verify_signature"] = False
        if not config.verify_exp:
            options["verify_exp"] = False
        if not config.verify_aud:
            options["verify_aud"] = False
        if not config.verify_iss:
            options["verify_iss"] = False
        
        # NBF (Not Before) validation is enabled by default in PyJWT
        # We explicitly control it here
        options["verify_nbf"] = True

        # Prepare kwargs for decode
        decode_kwargs: dict[str, Any] = {
            "algorithms": [config.algorithm],
            "options": options,
        }

        # Add audience and issuer if configured for verification
        if config.verify_aud and config.audience:
            decode_kwargs["audience"] = config.audience

        if config.verify_iss and config.issuer:
            decode_kwargs["issuer"] = config.issuer

        payload: dict[str, Any] = jwt.decode(token, config.secret_key, **decode_kwargs)
        
        # Additional custom NBF validation if token has the claim
        if "nbf" in payload:
            current_time = datetime.now(UTC)
            nbf_time = datetime.fromtimestamp(payload["nbf"], tz=UTC)
            if current_time < nbf_time:
                logger.warning(
                    f"Token not yet valid (nbf: {nbf_time}, current: {current_time})"
                )
                return None
        
        return payload

    except ExpiredSignatureError:
        logger.debug("Token has expired")
        return None
    except ImmatureSignatureError:
        logger.debug("Token is not yet valid (nbf claim)")
        return None
    except InvalidSignatureError:
        logger.warning("Token has invalid signature")
        return None
    except InvalidAudienceError:
        logger.warning("Token has invalid audience")
        return None
    except InvalidIssuerError:
        logger.warning("Token has invalid issuer")
        return None
    except InvalidKeyError:
        logger.error("Invalid key used for token verification")
        return None
    except DecodeError as e:
        logger.warning(f"Token decode error: {e}")
        return None
    except InvalidTokenError as e:
        logger.debug(f"Invalid token: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error decoding token: {e}")
        return None


def validate_token(token: str, token_type: str = "access") -> dict[str, Any] | None:
    """
    Validate a token and check its type.

    Args:
        token: JWT token string to validate
        token_type: Expected token type ('access' or 'refresh')

    Returns:
        Token payload if valid, None otherwise
    """
    payload = decode_token(token)

    if not payload:
        return None

    # Check token type if present
    if "type" in payload and payload["type"] != token_type:
        return None

    # Additional validation can be added here
    # For example, checking if token is revoked (requires database/cache lookup)

    return payload


def create_reset_token(
    subject: str,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a password reset token.

    Args:
        subject: Subject identifier (usually user ID or email)
        expires_delta: Optional custom expiration time

    Returns:
        Encoded JWT reset token string
    """
    config = get_cached_auth_config().jwt

    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + config.get_reset_token_timedelta()

    payload = {
        "sub": subject,
        "exp": expire,
        "type": "reset",
        "jti": str(uuid.uuid4()),  # Always include JTI for reset tokens
    }

    if config.include_iat:
        payload["iat"] = datetime.now(UTC)

    if config.issuer:
        payload["iss"] = config.issuer

    if config.audience:
        payload["aud"] = config.audience

    return jwt.encode(payload, config.secret_key, algorithm=config.algorithm)


def create_verification_token(
    subject: str,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create an email verification token.

    Args:
        subject: Subject identifier (usually user ID or email)
        expires_delta: Optional custom expiration time

    Returns:
        Encoded JWT verification token string
    """
    config = get_cached_auth_config().jwt

    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + config.get_verification_token_timedelta()

    payload = {
        "sub": subject,
        "exp": expire,
        "type": "verification",
        "jti": str(uuid.uuid4()),  # Always include JTI for verification tokens
    }

    if config.include_iat:
        payload["iat"] = datetime.now(UTC)

    if config.issuer:
        payload["iss"] = config.issuer

    if config.audience:
        payload["aud"] = config.audience

    return jwt.encode(payload, config.secret_key, algorithm=config.algorithm)
