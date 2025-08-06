"""Tests for JWT token utilities."""

from datetime import UTC, datetime, timedelta

from pattern_stack.atoms.security.jwt import (
    create_access_token,
    create_refresh_token,
    decode_token,
    validate_token,
)


class TestJwtToken:
    """Test JWT token creation and validation."""

    def test_create_access_token_with_default_expiration(self):
        """Test creating a token with default expiration."""
        subject = "user-123"
        claims = {"username": "testuser", "roles": ["viewer"]}

        token = create_access_token(subject, claims)

        assert isinstance(token, str)
        assert len(token) > 0

        # Decode to verify content
        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == subject
        assert payload["username"] == "testuser"
        assert payload["roles"] == ["viewer"]
        assert payload["type"] == "access"
        assert "exp" in payload
        assert "iat" in payload

    def test_create_access_token_with_custom_expiration(self):
        """Test creating a token with custom expiration."""
        subject = "user-456"
        expires_delta = timedelta(hours=1)

        token = create_access_token(subject, expires_delta=expires_delta)

        payload = decode_token(token)
        assert payload is not None

        # Verify expiration is approximately 1 hour from now
        exp_time = datetime.fromtimestamp(payload["exp"], tz=UTC)
        expected_exp = datetime.now(UTC) + expires_delta

        # Allow 60 second tolerance
        assert abs((exp_time - expected_exp).total_seconds()) < 60

    def test_create_refresh_token(self):
        """Test creating a refresh token."""
        subject = "user-789"

        token = create_refresh_token(subject)

        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == subject
        assert payload["type"] == "refresh"
        assert "exp" in payload

    def test_decode_token_valid(self):
        """Test decoding a valid token."""
        subject = "user-valid"
        claims = {"role": "admin"}

        token = create_access_token(subject, claims)
        payload = decode_token(token)

        assert payload is not None
        assert payload["sub"] == subject
        assert payload["role"] == "admin"

    def test_decode_token_invalid(self):
        """Test decoding an invalid token."""
        invalid_token = "invalid.token.here"

        payload = decode_token(invalid_token)

        assert payload is None

    def test_decode_token_expired(self):
        """Test that expired tokens are rejected."""
        subject = "user-expired"

        # Create token that expires immediately
        expires_delta = timedelta(seconds=-1)
        token = create_access_token(subject, expires_delta=expires_delta)

        # Should return None for expired token
        payload = decode_token(token)
        assert payload is None

    def test_validate_token_correct_type(self):
        """Test validating token with correct type."""
        subject = "user-123"

        access_token = create_access_token(subject)
        refresh_token = create_refresh_token(subject)

        # Validate access token
        access_payload = validate_token(access_token, "access")
        assert access_payload is not None
        assert access_payload["type"] == "access"

        # Validate refresh token
        refresh_payload = validate_token(refresh_token, "refresh")
        assert refresh_payload is not None
        assert refresh_payload["type"] == "refresh"

    def test_validate_token_wrong_type(self):
        """Test validating token with wrong type."""
        subject = "user-123"

        access_token = create_access_token(subject)

        # Try to validate access token as refresh token
        payload = validate_token(access_token, "refresh")
        assert payload is None

    def test_token_includes_standard_claims(self):
        """Test that tokens include configured standard claims."""
        subject = "user-claims"

        token = create_access_token(subject)
        payload = decode_token(token)

        assert payload is not None
        # These are included by default in our config
        assert "iat" in payload  # Issued at
        assert "jti" in payload  # JWT ID
        assert "exp" in payload  # Expiration

    def test_token_audience_and_issuer(self):
        """Test that tokens include audience and issuer claims."""
        subject = "user-aud-iss"

        token = create_access_token(subject)
        payload = decode_token(token)

        assert payload is not None
        # These should be set from config
        assert "iss" in payload
        assert "aud" in payload

    def test_custom_claims_preserved(self):
        """Test that custom claims are preserved in tokens."""
        subject = "user-custom"
        custom_claims = {
            "department": "engineering",
            "permissions": ["read", "write"],
            "session_id": "sess-12345",
        }

        token = create_access_token(subject, custom_claims)
        payload = decode_token(token)

        assert payload is not None
        assert payload["department"] == "engineering"
        assert payload["permissions"] == ["read", "write"]
        assert payload["session_id"] == "sess-12345"

    def test_token_uniqueness(self):
        """Test that tokens include unique JTI."""
        subject = "user-unique"

        token1 = create_access_token(subject)
        token2 = create_access_token(subject)

        payload1 = decode_token(token1)
        payload2 = decode_token(token2)

        assert payload1 is not None
        assert payload2 is not None

        # JTI should be different
        assert payload1["jti"] != payload2["jti"]
