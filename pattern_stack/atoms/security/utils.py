"""Security utility functions."""

import html
import logging
import re
import secrets
import string
import time
from collections import defaultdict
from typing import Any

# Rate limiting storage (in-memory fallback, Redis preferred)
_rate_limit_storage: dict[str, list[float]] = defaultdict(list)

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


def _get_redis_client() -> Any:
    """Get Redis client if available."""
    try:
        import redis

        from pattern_stack.atoms.config.settings import settings

        if settings.REDIS_ENABLED and settings.REDIS_URL:
            return redis.from_url(
                settings.REDIS_URL,
                socket_timeout=settings.REDIS_TIMEOUT,
                decode_responses=True,
            )
    except ImportError:
        logger.debug("Redis not available, falling back to in-memory storage")
    except Exception as e:
        logger.warning(f"Failed to connect to Redis: {e}")

    return None


def rate_limit_check(
    identifier: str,
    max_attempts: int = 5,
    window_seconds: int = 60,
) -> tuple[bool, int]:
    """
    Check if an identifier has exceeded rate limits.

    Uses Redis for distributed rate limiting if available,
    falls back to in-memory storage for single-process scenarios.

    Args:
        identifier: Unique identifier (e.g., IP address, user ID)
        max_attempts: Maximum attempts allowed in the window
        window_seconds: Time window in seconds

    Returns:
        Tuple of (is_allowed, remaining_attempts)
    """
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
    """In-memory rate limiting fallback."""
    current_time = time.time()
    window_start = current_time - window_seconds

    # Clean up old attempts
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


def sanitize_input(
    text: str,
    allow_html: bool = False,
    max_length: int | None = None,
    allowed_tags: set[str] | None = None,
    allowed_attributes: dict[str, set[str]] | None = None,
) -> str:
    """
    Sanitize user input to prevent XSS and injection attacks.

    For production use, consider using a dedicated library like 'bleach'
    for more comprehensive HTML sanitization.

    Args:
        text: Input text to sanitize
        allow_html: If False, escape HTML entities
        max_length: Maximum allowed length
        allowed_tags: Set of allowed HTML tags (if allow_html=True)
        allowed_attributes: Dict mapping tags to allowed attributes

    Returns:
        Sanitized text
    """
    if not text:
        return ""

    # Truncate if needed
    if max_length and len(text) > max_length:
        text = text[:max_length]

    # Remove control characters except whitespace
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

    # Escape HTML if not allowed
    if not allow_html:
        text = html.escape(text, quote=True)
    else:
        text = _sanitize_html(text, allowed_tags, allowed_attributes)

    return text.strip()


def _sanitize_html(
    text: str,
    allowed_tags: set[str] | None = None,
    allowed_attributes: dict[str, set[str]] | None = None,
) -> str:
    """
    Advanced HTML sanitization with configurable allowed elements.

    This is a basic implementation. For production, use a library like 'bleach'.
    """
    if allowed_tags is None:
        # Default safe tags
        allowed_tags = {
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
        }

    if allowed_attributes is None:
        allowed_attributes = {
            "a": {"href", "title"},
            "img": {"src", "alt", "title", "width", "height"},
            "blockquote": {"cite"},
        }

    # Remove dangerous tags completely
    dangerous_tags = {
        "script",
        "style",
        "object",
        "embed",
        "applet",
        "iframe",
        "frame",
        "frameset",
        "meta",
        "link",
        "base",
        "form",
        "input",
        "button",
        "select",
        "textarea",
        "option",
        "xml",
    }

    for tag in dangerous_tags:
        # Remove tag and its contents
        text = re.sub(
            f"<{tag}[^>]*>.*?</{tag}>", "", text, flags=re.IGNORECASE | re.DOTALL
        )
        # Remove self-closing tags
        text = re.sub(f"<{tag}[^>]*/?>", "", text, flags=re.IGNORECASE)

    # Remove disallowed tags (keep content)
    tag_pattern = r"<(/?)([a-zA-Z][a-zA-Z0-9]*)[^>]*>"

    def replace_tag(match: re.Match[str]) -> str:
        is_closing = match.group(1) == "/"
        tag_name = match.group(2).lower()

        if tag_name not in allowed_tags:
            return ""  # Remove tag but keep content

        if is_closing:
            return f"</{tag_name}>"

        # For opening tags, sanitize attributes
        full_match = match.group(0)
        return _sanitize_tag_attributes(full_match, tag_name, allowed_attributes)

    text = re.sub(tag_pattern, replace_tag, text, flags=re.IGNORECASE)

    # Remove dangerous protocols
    dangerous_protocols = ["javascript:", "data:", "vbscript:", "file:", "about:"]
    for protocol in dangerous_protocols:
        text = re.sub(
            f"\\b{re.escape(protocol)}[^\\s>]*", "", text, flags=re.IGNORECASE
        )

    # Remove event handlers and dangerous attributes
    event_handlers = [
        "onabort",
        "onblur",
        "onchange",
        "onclick",
        "ondblclick",
        "onerror",
        "onfocus",
        "onkeydown",
        "onkeypress",
        "onkeyup",
        "onload",
        "onmousedown",
        "onmousemove",
        "onmouseout",
        "onmouseover",
        "onmouseup",
        "onreset",
        "onresize",
        "onselect",
        "onsubmit",
        "onunload",
    ]

    for handler in event_handlers:
        text = re.sub(
            f"{handler}\\s*=\\s*[\"'][^\"']*[\"']", "", text, flags=re.IGNORECASE
        )
        text = re.sub(f"{handler}\\s*=\\s*[^\\s>]+", "", text, flags=re.IGNORECASE)

    return text


def _sanitize_tag_attributes(
    tag: str, tag_name: str, allowed_attributes: dict[str, set[str]]
) -> str:
    """Sanitize attributes within an HTML tag."""
    if tag_name not in allowed_attributes:
        # Return tag with no attributes
        return f"<{tag_name}>"

    allowed_attrs = allowed_attributes[tag_name]

    # Extract attributes
    attr_pattern = r'([a-zA-Z-]+)\s*=\s*["\']([^"\']*)["\']'
    attrs = re.findall(attr_pattern, tag)

    # Filter and sanitize attributes
    safe_attrs = []
    for attr_name, attr_value in attrs:
        if attr_name.lower() in allowed_attrs:
            # Additional sanitization for specific attributes
            if attr_name.lower() in ("href", "src", "cite") and not _is_safe_url(
                attr_value
            ):
                continue

            safe_attrs.append(f'{attr_name}="{html.escape(attr_value, quote=True)}"')

    if safe_attrs:
        return f"<{tag_name} {' '.join(safe_attrs)}>"
    return f"<{tag_name}>"


def _is_safe_url(url: str) -> bool:
    """Check if URL is safe for use in HTML attributes."""
    url = url.strip().lower()

    # Block dangerous protocols
    dangerous_protocols = [
        "javascript:",
        "data:",
        "vbscript:",
        "file:",
        "about:",
        "chrome:",
        "chrome-extension:",
        "moz-extension:",
    ]

    for protocol in dangerous_protocols:
        if url.startswith(protocol):
            return False

    # Allow relative URLs and safe protocols
    safe_protocols = ["http:", "https:", "mailto:", "tel:", "sms:"]

    # Relative URLs are safe
    if url.startswith("/") or not url.startswith(("http:", "https:")):
        return not url.startswith(
            "//"
        )  # Avoid protocol-relative URLs to untrusted hosts

    # Check if it starts with a safe protocol
    return any(url.startswith(protocol) for protocol in safe_protocols)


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
) -> str | None:
    """
    Extract client IP address from request headers.

    Args:
        request_headers: HTTP request headers
        trusted_proxies: List of trusted proxy IPs

    Returns:
        Client IP address or None
    """
    # Check X-Forwarded-For header if behind proxy
    x_forwarded_for = request_headers.get("X-Forwarded-For", "").strip()
    if x_forwarded_for:
        # Get the first IP in the chain
        ips = [ip.strip() for ip in x_forwarded_for.split(",")]
        if ips:
            return ips[0]

    # Check X-Real-IP header
    x_real_ip = request_headers.get("X-Real-IP", "").strip()
    if x_real_ip:
        return x_real_ip

    # Fall back to remote address
    return request_headers.get("Remote-Addr")
