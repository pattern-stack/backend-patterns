"""Security utility functions."""

import html
import re
import secrets
import string
import time
from collections import defaultdict

# Rate limiting storage (in-memory for now, use Redis in production)
_rate_limit_storage: dict[str, list[float]] = defaultdict(list)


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


def rate_limit_check(
    identifier: str,
    max_attempts: int = 5,
    window_seconds: int = 60,
) -> tuple[bool, int]:
    """
    Check if an identifier has exceeded rate limits.

    Args:
        identifier: Unique identifier (e.g., IP address, user ID)
        max_attempts: Maximum attempts allowed in the window
        window_seconds: Time window in seconds

    Returns:
        Tuple of (is_allowed, remaining_attempts)
    """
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
) -> str:
    """
    Sanitize user input to prevent XSS and injection attacks.

    Args:
        text: Input text to sanitize
        allow_html: If False, escape HTML entities
        max_length: Maximum allowed length

    Returns:
        Sanitized text
    """
    if not text:
        return ""

    # Truncate if needed
    if max_length and len(text) > max_length:
        text = text[:max_length]

    # Remove null bytes
    text = text.replace("\x00", "")

    # Escape HTML if not allowed
    if not allow_html:
        text = html.escape(text)
    else:
        # If HTML is allowed, still sanitize dangerous tags
        # This is a basic implementation - use a proper library like bleach in production
        dangerous_tags = [
            "script",
            "iframe",
            "object",
            "embed",
            "form",
            "input",
            "button",
            "select",
            "textarea",
            "style",
            "link",
            "meta",
            "base",
        ]
        for tag in dangerous_tags:
            # Remove opening tags
            text = re.sub(f"<{tag}[^>]*>", "", text, flags=re.IGNORECASE)
            # Remove closing tags
            text = re.sub(f"</{tag}>", "", text, flags=re.IGNORECASE)

        # Remove dangerous attributes
        dangerous_attrs = ["onclick", "onload", "onerror", "onmouseover", "javascript:"]
        for attr in dangerous_attrs:
            text = re.sub(
                f"{attr}\\s*=\\s*[\"'][^\"']*[\"']", "", text, flags=re.IGNORECASE
            )
            text = re.sub(f"{attr}\\s*=\\s*[^\\s>]+", "", text, flags=re.IGNORECASE)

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
