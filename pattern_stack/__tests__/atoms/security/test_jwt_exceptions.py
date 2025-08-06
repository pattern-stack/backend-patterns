"""Tests for JWT exception handling."""

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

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

from pattern_stack.atoms.config.auth import JWTConfig
from pattern_stack.atoms.security.jwt import (
    create_access_token,
    decode_token,
    validate_token,
)


class TestJWTExceptions:
    """Test JWT exception handling scenarios."""

    def test_decode_expired_token(self):
        """Test decoding an expired token."""
        # Create a token that's already expired
        token = create_access_token("user123", expires_delta=timedelta(seconds=-1))

        # Should return None for expired token
        result = decode_token(token)
        assert result is None

    def test_decode_token_with_nbf_claim(self):
        """Test decoding token with NBF (not before) claim."""
        with patch(
            "pattern_stack.atoms.security.jwt.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.jwt = JWTConfig()
            config.jwt.include_nbf = True
            config.jwt.verify_signature = True
            config.jwt.verify_exp = True
            mock_config.return_value = config

            # Create a token that's not yet valid
            future_time = datetime.now(UTC) + timedelta(minutes=5)
            payload = {
                "sub": "user123",
                "exp": datetime.now(UTC) + timedelta(hours=1),
                "nbf": future_time,  # Not valid yet
            }

            token = jwt.encode(payload, config.jwt.secret_key, algorithm="HS256")

            # Should return None for immature token
            result = decode_token(token)
            assert result is None

    def test_decode_token_with_invalid_signature(self):
        """Test decoding token with invalid signature."""
        # Create a valid token
        token = create_access_token("user123")

        # Tamper with the signature
        parts = token.split(".")
        tampered_token = f"{parts[0]}.{parts[1]}.invalid_signature"

        # Should return None for invalid signature
        result = decode_token(tampered_token)
        assert result is None

    def test_decode_token_with_invalid_audience(self):
        """Test decoding token with invalid audience."""
        with patch(
            "pattern_stack.atoms.security.jwt.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.jwt = JWTConfig()
            config.jwt.verify_aud = True
            config.jwt.audience = "expected-audience"
            mock_config.return_value = config

            # Create token with wrong audience
            payload = {
                "sub": "user123",
                "exp": datetime.now(UTC) + timedelta(hours=1),
                "aud": "wrong-audience",
            }

            token = jwt.encode(payload, config.jwt.secret_key, algorithm="HS256")

            # Should return None for invalid audience
            result = decode_token(token)
            assert result is None

    def test_decode_token_with_invalid_issuer(self):
        """Test decoding token with invalid issuer."""
        with patch(
            "pattern_stack.atoms.security.jwt.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.jwt = JWTConfig()
            config.jwt.verify_iss = True
            config.jwt.issuer = "expected-issuer"
            mock_config.return_value = config

            # Create token with wrong issuer
            payload = {
                "sub": "user123",
                "exp": datetime.now(UTC) + timedelta(hours=1),
                "iss": "wrong-issuer",
            }

            token = jwt.encode(payload, config.jwt.secret_key, algorithm="HS256")

            # Should return None for invalid issuer
            result = decode_token(token)
            assert result is None

    def test_decode_token_with_invalid_key(self):
        """Test decoding token with invalid key."""
        # Create token with one key
        token = create_access_token("user123")

        # Try to decode with different key
        with patch(
            "pattern_stack.atoms.security.jwt.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.jwt = JWTConfig()
            config.jwt.secret_key = "different_key"
            mock_config.return_value = config

            # Should return None for invalid key
            result = decode_token(token)
            assert result is None

    def test_decode_malformed_token(self):
        """Test decoding a malformed token."""
        malformed_tokens = [
            "not.a.token",
            "invalid_base64..",
            "only.two",
            "",
            "a" * 1000,  # Very long string
        ]

        for token in malformed_tokens:
            result = decode_token(token)
            assert result is None, f"Expected None for malformed token: {token}"

    def test_decode_token_generic_exception(self):
        """Test handling of unexpected exceptions during decode."""
        with patch("pattern_stack.atoms.security.jwt.jwt.decode") as mock_decode:
            # Simulate unexpected exception
            mock_decode.side_effect = Exception("Unexpected error")

            token = "some.valid.token"
            result = decode_token(token)
            assert result is None

    def test_nbf_custom_validation(self):
        """Test custom NBF validation when NBF is in payload."""
        with patch(
            "pattern_stack.atoms.security.jwt.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.jwt = JWTConfig()
            config.jwt.verify_signature = False  # Disable signature check for test
            mock_config.return_value = config

            # Create token with NBF in the past (valid)
            past_time = datetime.now(UTC) - timedelta(minutes=5)
            payload = {
                "sub": "user123",
                "exp": datetime.now(UTC) + timedelta(hours=1),
                "nbf": past_time.timestamp(),
            }

            token = jwt.encode(payload, "secret", algorithm="HS256")
            result = decode_token(token)
            assert result is not None
            assert result["sub"] == "user123"

    def test_validate_token_with_wrong_type(self):
        """Test validate_token with mismatched token type."""
        # Create an access token
        access_token = create_access_token("user123")

        # Try to validate as refresh token
        result = validate_token(access_token, "refresh")
        assert result is None

    @patch("pattern_stack.atoms.security.jwt.logger")
    def test_exception_logging(self, mock_logger):
        """Test that exceptions are properly logged."""
        # Test expired token logging
        expired_token = create_access_token(
            "user123", expires_delta=timedelta(seconds=-1)
        )
        decode_token(expired_token)
        mock_logger.debug.assert_called()

        # Test invalid signature logging
        token = create_access_token("user123")
        tampered = f"{token.rsplit('.', 1)[0]}.invalid"
        decode_token(tampered)
        mock_logger.warning.assert_called()

    def test_all_jwt_exception_types(self):
        """Test handling of all JWT exception types."""
        with patch("pattern_stack.atoms.security.jwt.jwt.decode") as mock_decode:
            exceptions = [
                (ExpiredSignatureError, "Token has expired"),
                (ImmatureSignatureError, "Token is not yet valid"),
                (InvalidSignatureError, "Invalid signature"),
                (InvalidAudienceError, "Invalid audience"),
                (InvalidIssuerError, "Invalid issuer"),
                (InvalidKeyError, "Invalid key"),
                (DecodeError, "Decode error"),
                (InvalidTokenError, "Invalid token"),
            ]

            for exc_class, msg in exceptions:
                mock_decode.side_effect = exc_class(msg)
                result = decode_token("some.token")
                assert result is None, f"Expected None for {exc_class.__name__}"

    def test_token_without_optional_claims(self):
        """Test tokens without optional claims."""
        with patch(
            "pattern_stack.atoms.security.jwt.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.jwt = JWTConfig()
            config.jwt.include_iat = False
            config.jwt.include_jti = False
            config.jwt.include_nbf = False
            config.jwt.issuer = None
            config.jwt.audience = None
            mock_config.return_value = config

            # Create token without optional claims
            token = create_access_token("user123")
            payload = decode_token(token)

            assert payload is not None
            assert "iat" not in payload
            assert "iss" not in payload
            assert "aud" not in payload
