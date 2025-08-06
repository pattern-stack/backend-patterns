"""Tests for security utility functions."""

import time
from unittest.mock import patch

import pytest

from pattern_stack.atoms.security.utils import (
    _rate_limit_storage,
    constant_time_compare,
    generate_csrf_token,
    generate_otp,
    generate_secure_filename,
    generate_token,
    get_client_ip,
    is_safe_redirect_url,
    mask_sensitive_data,
    rate_limit_check,
    sanitize_input,
)


class TestTokenGeneration:
    """Test token and OTP generation functions."""

    def test_generate_token_default(self):
        """Test generating a token with default settings."""
        token = generate_token()
        assert isinstance(token, str)
        assert len(token) == 32
        # Should only contain alphanumeric characters
        assert token.isalnum()

    def test_generate_token_custom_length(self):
        """Test generating a token with custom length."""
        token = generate_token(length=16)
        assert len(token) == 16
        
        token = generate_token(length=64)
        assert len(token) == 64

    def test_generate_token_custom_alphabet(self):
        """Test generating a token with custom alphabet."""
        token = generate_token(length=20, alphabet="ABC123")
        assert len(token) == 20
        assert all(c in "ABC123" for c in token)

    def test_generate_token_uniqueness(self):
        """Test that generated tokens are unique."""
        tokens = [generate_token() for _ in range(100)]
        assert len(set(tokens)) == 100  # All unique

    def test_generate_otp_numeric(self):
        """Test generating numeric OTP."""
        otp = generate_otp()
        assert isinstance(otp, str)
        assert len(otp) == 6
        assert otp.isdigit()

    def test_generate_otp_alphanumeric(self):
        """Test generating alphanumeric OTP."""
        otp = generate_otp(numeric_only=False)
        assert len(otp) == 6
        # Should contain uppercase letters and digits
        assert all(c.isupper() or c.isdigit() for c in otp)

    def test_generate_otp_custom_length(self):
        """Test generating OTP with custom length."""
        otp = generate_otp(length=4)
        assert len(otp) == 4
        
        otp = generate_otp(length=8)
        assert len(otp) == 8


class TestRateLimiting:
    """Test rate limiting functionality."""

    def test_rate_limit_check_within_limit(self):
        """Test rate limiting within allowed limits."""
        identifier = "test_user_1"
        
        # Clear any existing data
        _rate_limit_storage.clear()
        
        # First few attempts should be allowed
        for i in range(5):
            allowed, remaining = rate_limit_check(identifier, max_attempts=5)
            if i < 5:
                assert allowed
                assert remaining == 4 - i

    def test_rate_limit_check_exceeded(self):
        """Test rate limiting when limit is exceeded."""
        identifier = "test_user_2"
        
        # Clear any existing data
        _rate_limit_storage.clear()
        
        # Make max attempts
        for _ in range(3):
            rate_limit_check(identifier, max_attempts=3)
        
        # Next attempt should be blocked
        allowed, remaining = rate_limit_check(identifier, max_attempts=3)
        assert not allowed
        assert remaining == 0

    def test_rate_limit_check_window_expiry(self):
        """Test rate limit window expiry."""
        identifier = "test_user_3"
        
        # Clear any existing data
        _rate_limit_storage.clear()
        
        # Make some attempts
        for _ in range(2):
            rate_limit_check(identifier, max_attempts=3, window_seconds=1)
        
        # Wait for window to expire
        time.sleep(1.1)
        
        # Should be allowed again
        allowed, remaining = rate_limit_check(identifier, max_attempts=3, window_seconds=1)
        assert allowed
        assert remaining == 2


class TestInputSanitization:
    """Test input sanitization functions."""

    def test_sanitize_input_basic(self):
        """Test basic input sanitization."""
        # Normal text should pass through
        text = "Hello, World!"
        assert sanitize_input(text) == "Hello, World!"
        
        # Empty string
        assert sanitize_input("") == ""
        
        # Whitespace should be stripped
        assert sanitize_input("  text  ") == "text"

    def test_sanitize_input_html_escape(self):
        """Test HTML escaping in sanitization."""
        text = "<script>alert('XSS')</script>"
        sanitized = sanitize_input(text, allow_html=False)
        assert "&lt;script&gt;" in sanitized
        assert "<script>" not in sanitized

    def test_sanitize_input_max_length(self):
        """Test input truncation."""
        text = "a" * 100
        sanitized = sanitize_input(text, max_length=50)
        assert len(sanitized) == 50

    def test_sanitize_input_null_bytes(self):
        """Test null byte removal."""
        text = "hello\x00world"
        sanitized = sanitize_input(text)
        assert sanitized == "helloworld"
        assert "\x00" not in sanitized

    def test_sanitize_input_dangerous_html(self):
        """Test removal of dangerous HTML tags."""
        text = """
        <p>Safe content</p>
        <script>alert('XSS')</script>
        <iframe src="evil.com"></iframe>
        <form action="steal.php">
        <input type="password">
        </form>
        """
        sanitized = sanitize_input(text, allow_html=True)
        
        # Safe tags should remain
        assert "<p>" in sanitized
        
        # Dangerous tags should be removed
        assert "<script>" not in sanitized
        assert "<iframe>" not in sanitized
        assert "<form>" not in sanitized
        assert "<input>" not in sanitized

    def test_sanitize_input_dangerous_attributes(self):
        """Test removal of dangerous HTML attributes."""
        text = '<div onclick="alert(1)" onload="evil()">Content</div>'
        sanitized = sanitize_input(text, allow_html=True)
        
        assert "onclick" not in sanitized
        assert "onload" not in sanitized
        assert "<div>" in sanitized or "<div" in sanitized


class TestFilenameGeneration:
    """Test secure filename generation."""

    def test_generate_secure_filename_basic(self):
        """Test basic filename generation."""
        filename = generate_secure_filename("document.pdf")
        
        # Should have random suffix
        assert filename.endswith(".pdf")
        assert "_" in filename
        assert "document" in filename

    def test_generate_secure_filename_dangerous_chars(self):
        """Test removal of dangerous characters."""
        filename = generate_secure_filename("../../etc/passwd.txt")
        
        # Path traversal characters should be replaced
        assert "/" not in filename
        assert ".." not in filename
        assert filename.endswith(".txt")

    def test_generate_secure_filename_no_extension(self):
        """Test filename without extension."""
        filename = generate_secure_filename("document")
        
        assert "document" in filename
        assert "." not in filename.split("_")[-1]  # No extension in random part

    def test_generate_secure_filename_long_name(self):
        """Test truncation of long filenames."""
        long_name = "a" * 100 + ".txt"
        filename = generate_secure_filename(long_name)
        
        # Name part should be truncated to 50 chars
        name_part = filename.split("_")[0]
        assert len(name_part) <= 50


class TestDataMasking:
    """Test sensitive data masking."""

    def test_mask_sensitive_data_basic(self):
        """Test basic data masking."""
        data = "1234567890123456"
        masked = mask_sensitive_data(data)
        
        # Should show first 4 and last 4
        assert masked.startswith("1234")
        assert masked.endswith("3456")
        assert "********" in masked

    def test_mask_sensitive_data_short(self):
        """Test masking short data."""
        data = "12345678"
        masked = mask_sensitive_data(data)
        
        # Too short to mask partially
        assert masked == "********"

    def test_mask_sensitive_data_custom_visible(self):
        """Test custom visible character counts."""
        data = "ABCDEFGHIJKLMNOP"
        masked = mask_sensitive_data(data, visible_start=2, visible_end=2)
        
        assert masked.startswith("AB")
        assert masked.endswith("OP")
        assert "************" in masked

    def test_mask_sensitive_data_custom_char(self):
        """Test custom mask character."""
        data = "1234567890"
        masked = mask_sensitive_data(data, mask_char="X", visible_start=2, visible_end=2)
        
        assert masked == "12XXXXXX90"

    def test_mask_sensitive_data_empty(self):
        """Test masking empty data."""
        assert mask_sensitive_data("") == ""
        assert mask_sensitive_data(None) == ""


class TestURLValidation:
    """Test URL safety validation."""

    def test_is_safe_redirect_url_relative(self):
        """Test relative URLs are safe."""
        assert is_safe_redirect_url("/dashboard")
        assert is_safe_redirect_url("/users/profile")
        assert not is_safe_redirect_url("//evil.com")

    def test_is_safe_redirect_url_dangerous(self):
        """Test dangerous URLs are rejected."""
        assert not is_safe_redirect_url("javascript:alert(1)")
        assert not is_safe_redirect_url("data:text/html,<script>alert(1)</script>")
        assert not is_safe_redirect_url("vbscript:msgbox")

    def test_is_safe_redirect_url_allowed_hosts(self):
        """Test URL validation with allowed hosts."""
        allowed = ["example.com", "app.example.com"]
        
        assert is_safe_redirect_url("https://example.com/page", allowed)
        assert is_safe_redirect_url("https://app.example.com/page", allowed)
        assert not is_safe_redirect_url("https://evil.com/page", allowed)

    def test_is_safe_redirect_url_empty(self):
        """Test empty URL handling."""
        assert not is_safe_redirect_url("")
        assert not is_safe_redirect_url(None)


class TestConstantTimeCompare:
    """Test constant time string comparison."""

    def test_constant_time_compare_equal(self):
        """Test comparing equal strings."""
        assert constant_time_compare("secret123", "secret123")
        assert constant_time_compare("", "")
        assert constant_time_compare("a", "a")

    def test_constant_time_compare_not_equal(self):
        """Test comparing different strings."""
        assert not constant_time_compare("secret123", "secret456")
        assert not constant_time_compare("short", "longer")
        assert not constant_time_compare("a", "b")

    def test_constant_time_compare_length_diff(self):
        """Test comparing strings of different length."""
        assert not constant_time_compare("short", "much_longer_string")
        assert not constant_time_compare("", "not_empty")


class TestCSRFToken:
    """Test CSRF token generation."""

    def test_generate_csrf_token(self):
        """Test CSRF token generation."""
        token = generate_csrf_token()
        
        assert isinstance(token, str)
        assert len(token) > 20  # URL-safe tokens are longer
        
        # Should be unique
        token2 = generate_csrf_token()
        assert token != token2


class TestClientIP:
    """Test client IP extraction."""

    def test_get_client_ip_x_forwarded_for(self):
        """Test getting IP from X-Forwarded-For header."""
        headers = {
            "X-Forwarded-For": "203.0.113.1, 198.51.100.2",
            "Remote-Addr": "10.0.0.1"
        }
        
        ip = get_client_ip(headers)
        assert ip == "203.0.113.1"  # First IP in chain

    def test_get_client_ip_x_real_ip(self):
        """Test getting IP from X-Real-IP header."""
        headers = {
            "X-Real-IP": "203.0.113.1",
            "Remote-Addr": "10.0.0.1"
        }
        
        ip = get_client_ip(headers)
        assert ip == "203.0.113.1"

    def test_get_client_ip_remote_addr(self):
        """Test falling back to Remote-Addr."""
        headers = {
            "Remote-Addr": "203.0.113.1"
        }
        
        ip = get_client_ip(headers)
        assert ip == "203.0.113.1"

    def test_get_client_ip_empty_headers(self):
        """Test with empty forwarding headers."""
        headers = {
            "X-Forwarded-For": "",
            "X-Real-IP": "",
            "Remote-Addr": "203.0.113.1"
        }
        
        ip = get_client_ip(headers)
        assert ip == "203.0.113.1"

    def test_get_client_ip_no_headers(self):
        """Test with no IP headers."""
        headers = {}
        ip = get_client_ip(headers)
        assert ip is None