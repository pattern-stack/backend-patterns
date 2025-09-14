"""Security utility functions."""

import html
import logging
import re
import secrets
import string
import time
from collections import defaultdict
from functools import lru_cache
from typing import Any

import bleach
import redis
from redis import Redis

from pattern_stack.atoms.config.auth import get_cached_auth_config

# Get configured storage size
_config = get_cached_auth_config().limits


# Memory-bounded rate limiting storage with LRU eviction
@lru_cache(maxsize=1)
def _get_rate_limit_storage() -> dict[str, list[float]]:
    """Get rate limit storage with bounded size."""
    return defaultdict(list)


# Get the storage instance
_rate_limit_storage = _get_rate_limit_storage()

logger = logging.getLogger(__name__)


def generate_token(length: int = 32, alphabet: str | None = None) -> str:
    """
    Generate a secure random token.

    Args:
        length: Length of the token
        alphabet: Characters to use (default: alphanumeric)

    Returns:
        Random token string
    """
    if alphabet is None:
        alphabet = string.ascii_letters + string.digits

    return "".join(secrets.choice(alphabet) for _ in range(length))


def generate_otp(length: int = 6, numeric_only: bool = True) -> str:
    """
    Generate a one-time password (OTP).

    Args:
        length: Length of the OTP (default: 6)
        numeric_only: If True, use only digits (default: True)

    Returns:
        OTP string
    """
    alphabet = string.digits if numeric_only else string.ascii_uppercase + string.digits

    return "".join(secrets.choice(alphabet) for _ in range(length))


def _get_redis_client() -> Redis | None:
    """Get Redis client if available."""
    try:
        from pattern_stack.atoms.config.settings import settings

        if settings.REDIS_ENABLED and settings.REDIS_URL:
            return redis.from_url(  # type: ignore[no-untyped-call, no-any-return]
                settings.REDIS_URL,
                socket_timeout=settings.REDIS_TIMEOUT,
                decode_responses=True,
            )
        return None
    except ImportError:
        logger.debug("Redis not available, falling back to in-memory storage")
    except Exception as e:
        logger.warning(f"Failed to connect to Redis: {e}")

    return None


def rate_limit_check(
    identifier: str,
    max_attempts: int | None = None,
    window_seconds: int | None = None,
) -> tuple[bool, int]:
    """
    Check if an identifier has exceeded rate limits.

    Uses Redis for distributed rate limiting if available,
    falls back to in-memory storage for single-process scenarios.

    Args:
        identifier: Unique identifier (e.g., IP address, user ID)
        max_attempts: Maximum attempts allowed in the window (uses config default if None)
        window_seconds: Time window in seconds (uses config default if None)

    Returns:
        Tuple of (is_allowed, remaining_attempts)
    """
    # Use config defaults if not specified
    config = get_cached_auth_config().limits
    max_attempts = max_attempts or config.rate_limit_max_attempts
    window_seconds = window_seconds or config.rate_limit_window_seconds
    redis_client = _get_redis_client()

    if redis_client:
        return _redis_rate_limit_check(
            redis_client, identifier, max_attempts, window_seconds
        )
    return _memory_rate_limit_check(identifier, max_attempts, window_seconds)


def _redis_rate_limit_check(
    redis_client: Any,
    identifier: str,
    max_attempts: int,
    window_seconds: int,
) -> tuple[bool, int]:
    """Redis-based rate limiting with sliding window."""
    try:
        current_time = time.time()
        window_start = current_time - window_seconds
        key = f"rate_limit:{identifier}"

        # Use Redis pipeline for atomic operations
        pipe = redis_client.pipeline()

        # Remove expired entries
        pipe.zremrangebyscore(key, 0, window_start)

        # Count current attempts
        pipe.zcard(key)

        # Add current attempt (with small random component to avoid collisions)
        attempt_score = current_time + (time.time() % 1) * 0.001
        pipe.zadd(key, {str(attempt_score): attempt_score})

        # Set expiration
        pipe.expire(key, window_seconds + 60)  # Extra buffer

        # Execute pipeline
        results = pipe.execute()

        # Get attempt count (after cleanup, before adding current)
        attempts = results[1]

        if attempts >= max_attempts:
            # Remove the attempt we just added since we're over limit
            redis_client.zrem(key, str(attempt_score))
            return False, 0

        return True, max_attempts - attempts - 1

    except Exception as e:
        logger.error(f"Redis rate limiting failed: {e}")
        # Fall back to in-memory
        return _memory_rate_limit_check(identifier, max_attempts, window_seconds)


def _memory_rate_limit_check(
    identifier: str,
    max_attempts: int,
    window_seconds: int,
) -> tuple[bool, int]:
    """In-memory rate limiting fallback with size limits."""
    current_time = time.time()
    window_start = current_time - window_seconds

    # Check storage size limit
    config = get_cached_auth_config().limits
    if len(_rate_limit_storage) >= config.rate_limit_storage_max_size:
        # Clean up oldest entries when at capacity
        _cleanup_old_rate_limit_entries(window_start)

    # Clean up old attempts for this identifier
    if identifier in _rate_limit_storage:
        _rate_limit_storage[identifier] = [
            t for t in _rate_limit_storage[identifier] if t > window_start
        ]

    # Count attempts in current window
    attempts = len(_rate_limit_storage[identifier])

    if attempts >= max_attempts:
        return False, 0

    # Record this attempt
    _rate_limit_storage[identifier].append(current_time)

    return True, max_attempts - attempts - 1


def _cleanup_old_rate_limit_entries(cutoff_time: float) -> None:
    """Clean up old rate limit entries to prevent unbounded growth."""
    to_remove = []
    for key, timestamps in _rate_limit_storage.items():
        # Remove entries with no recent activity
        recent = [t for t in timestamps if t > cutoff_time]
        if not recent:
            to_remove.append(key)
        else:
            _rate_limit_storage[key] = recent

    # Remove empty keys
    for key in to_remove:
        del _rate_limit_storage[key]


def sanitize_input(
    text: str,
    allow_html: bool = False,
    max_length: int | None = None,
    allowed_tags: list[str] | None = None,
    allowed_attributes: dict[str, list[str]] | None = None,
) -> str:
    """
    Sanitize user input to prevent XSS and injection attacks.

    Uses the 'bleach' library for comprehensive HTML sanitization.

    Args:
        text: Input text to sanitize
        allow_html: If False, escape HTML entities
        max_length: Maximum allowed length (uses config default if None)
        allowed_tags: List of allowed HTML tags (if allow_html=True)
        allowed_attributes: Dict mapping tags to allowed attributes

    Returns:
        Sanitized text
    """
    if not text:
        return ""

    # Use config default if max_length not specified
    config = get_cached_auth_config().limits
    if max_length is None:
        max_length = (
            config.max_html_input_length
            if allow_html
            else config.max_input_length_default
        )

    # Truncate if needed
    if max_length and len(text) > max_length:
        text = text[:max_length]

    # Remove control characters except whitespace
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

    # Sanitize HTML or escape it
    if not allow_html:
        text = html.escape(text, quote=True)
    else:
        # Use bleach for proper HTML sanitization
        if allowed_tags is None:
            # Default safe tags
            allowed_tags = [
                "p",
                "br",
                "strong",
                "em",
                "u",
                "i",
                "b",
                "h1",
                "h2",
                "h3",
                "h4",
                "h5",
                "h6",
                "ul",
                "ol",
                "li",
                "blockquote",
                "pre",
                "code",
                "a",
                "span",
                "div",
            ]

        if allowed_attributes is None:
            # Default safe attributes
            allowed_attributes = {
                "a": ["href", "title", "target"],
                "span": ["class"],
                "div": ["class"],
            }

        # Clean with bleach
        text = bleach.clean(
            text,
            tags=allowed_tags,
            attributes=allowed_attributes,
            strip=True,
            strip_comments=True,
        )

    return text.strip()


def generate_secure_filename(original_filename: str) -> str:
    """
    Generate a secure filename from user input.

    Args:
        original_filename: Original filename from user

    Returns:
        Secure filename with dangerous characters removed
    """
    # Get file extension
    parts = original_filename.rsplit(".", 1)
    if len(parts) == 2:
        name, ext = parts
        # Sanitize extension
        ext = re.sub(r"[^a-zA-Z0-9]", "", ext)[:10]
    else:
        name = original_filename
        ext = ""

    # Sanitize name
    name = re.sub(r"[^a-zA-Z0-9_-]", "_", name)[:50]

    # Add random suffix to prevent collisions
    random_suffix = generate_token(8)

    if ext:
        return f"{name}_{random_suffix}.{ext}"
    return f"{name}_{random_suffix}"


def mask_sensitive_data(
    data: str,
    mask_char: str = "*",
    visible_start: int = 4,
    visible_end: int = 4,
) -> str:
    """
    Mask sensitive data like tokens or credit card numbers.

    Args:
        data: Sensitive data to mask
        mask_char: Character to use for masking
        visible_start: Number of characters to show at start
        visible_end: Number of characters to show at end

    Returns:
        Masked string
    """
    if not data or len(data) <= (visible_start + visible_end):
        return mask_char * len(data) if data else ""

    masked_length = len(data) - visible_start - visible_end
    return data[:visible_start] + (mask_char * masked_length) + data[-visible_end:]


def is_safe_redirect_url(url: str, allowed_hosts: list[str] | None = None) -> bool:
    """
    Check if a URL is safe for redirection.

    Args:
        url: URL to check
        allowed_hosts: List of allowed host names

    Returns:
        True if URL is safe, False otherwise
    """
    if not url:
        return False

    # Reject URLs with multiple slashes (e.g., //evil.com)
    if url.startswith("//"):
        return False

    # Reject javascript: and data: URLs
    if url.lower().startswith(("javascript:", "data:", "vbscript:")):
        return False

    # Allow relative URLs
    if url.startswith("/") and not url.startswith("//"):
        return True

    # Check against allowed hosts if provided
    if allowed_hosts:
        from urllib.parse import urlparse

        parsed = urlparse(url)
        return parsed.hostname in allowed_hosts if parsed.hostname else False

    # Default to rejecting absolute URLs if no allowed hosts specified
    return False


def constant_time_compare(val1: str, val2: str) -> bool:
    """
    Compare two strings in constant time to prevent timing attacks.

    Args:
        val1: First string
        val2: Second string

    Returns:
        True if strings are equal, False otherwise
    """
    if len(val1) != len(val2):
        return False

    result = 0
    for x, y in zip(val1, val2):
        result |= ord(x) ^ ord(y)

    return result == 0


def generate_csrf_token() -> str:
    """
    Generate a CSRF protection token.

    Returns:
        CSRF token string
    """
    return secrets.token_urlsafe(32)


def get_client_ip(
    request_headers: dict[str, str],
    trusted_proxies: list[str] | None = None,
    remote_addr: str | None = None,
) -> str | None:
    """
    Extract client IP address from request headers with proxy chain validation.

    Args:
        request_headers: HTTP request headers
        trusted_proxies: List of trusted proxy IPs or CIDR blocks
        remote_addr: Direct remote address (if available)

    Returns:
        Client IP address or None if invalid
    """
    import ipaddress

    config = get_cached_auth_config().limits

    # Use configured trusted proxies if not provided
    if trusted_proxies is None:
        trusted_proxies = config.trusted_proxy_networks

    # Validate proxy chain
    def is_trusted_proxy(ip: str) -> bool:
        """Check if IP is in trusted proxy list."""
        try:
            ip_obj = ipaddress.ip_address(ip)
            for proxy in trusted_proxies:
                try:
                    # Check if it's a CIDR block
                    if "/" in proxy:
                        network = ipaddress.ip_network(proxy)
                        if ip_obj in network:
                            return True
                    # Direct IP comparison
                    elif str(ip_obj) == proxy:
                        return True
                except (ValueError, ipaddress.AddressValueError):
                    logger.warning(f"Invalid proxy configuration: {proxy}")
            return False
        except (ValueError, ipaddress.AddressValueError):
            return False

    # Get direct IP
    direct_ip = remote_addr or request_headers.get("Remote-Addr", "")

    # If trusted proxies are configured, validate the request
    if trusted_proxies and not is_trusted_proxy(direct_ip):
        # Request not from trusted proxy, return direct IP only
        return direct_ip

    # Check X-Forwarded-For header
    x_forwarded_for = request_headers.get("X-Forwarded-For", "").strip()
    if x_forwarded_for:
        # Parse the proxy chain
        ips = [ip.strip() for ip in x_forwarded_for.split(",")]

        # Validate chain length if trusted proxies configured
        if trusted_proxies and len(ips) > config.max_proxy_chain_length:
            logger.warning(
                f"Proxy chain too long: {len(ips)} > {config.max_proxy_chain_length}"
            )
            return None

        # Validate each IP in the chain if trusted proxies configured
        if trusted_proxies:
            for ip in ips:
                try:
                    ipaddress.ip_address(ip)
                except (ValueError, ipaddress.AddressValueError):
                    logger.warning(f"Invalid IP in proxy chain: {ip}")
                    return None

        # Return the first IP (original client)
        if ips:
            return ips[0]

    # Check X-Real-IP header
    x_real_ip = request_headers.get("X-Real-IP", "").strip()
    if x_real_ip:
        try:
            ipaddress.ip_address(x_real_ip)
            return x_real_ip
        except (ValueError, ipaddress.AddressValueError):
            logger.warning(f"Invalid X-Real-IP: {x_real_ip}")

    # Fall back to remote address
    return direct_ip if direct_ip else None
