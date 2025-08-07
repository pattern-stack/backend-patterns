"""Tests for JWT token blacklist functionality."""

import time
from unittest.mock import MagicMock, patch

import pytest

from pattern_stack.atoms.security.jwt import (
    _token_blacklist,
    cleanup_blacklist,
    create_access_token,
    is_token_revoked,
    revoke_token,
    validate_token,
)


class TestJWTBlacklist:
    """Test JWT token blacklist functionality."""

    def setup_method(self):
        """Clear blacklist before each test."""
        global _token_blacklist
        _token_blacklist.clear()

    def teardown_method(self):
        """Clear blacklist after each test."""
        global _token_blacklist
        _token_blacklist.clear()

    def test_revoke_token_with_jti(self):
        """Test revoking a token by JTI."""
        jti = "test-jti-123"
        result = revoke_token(jti=jti)

        assert result is True
        assert jti in _token_blacklist

    def test_revoke_token_with_token(self):
        """Test revoking a token by full token."""
        token = create_access_token("user123")
        result = revoke_token(token=token)

        assert result is True
        # Token should have JTI that gets extracted

    def test_revoke_token_no_params(self):
        """Test revoking token with no parameters."""
        result = revoke_token()
        assert result is False

    def test_revoke_token_without_jti_in_payload(self):
        """Test revoking a token that has no JTI in payload."""
        with patch("pattern_stack.atoms.security.jwt.decode_token") as mock_decode:
            mock_decode.return_value = {"sub": "user123"}  # No JTI

            token = "some.token.without.jti"
            result = revoke_token(token=token)

            assert result is True
            assert token in _token_blacklist  # Full token used as identifier

    def test_revoke_token_with_invalid_token(self):
        """Test revoking an invalid token."""
        with patch("pattern_stack.atoms.security.jwt.decode_token") as mock_decode:
            mock_decode.return_value = None  # Invalid token

            token = "invalid.token"
            result = revoke_token(token=token)

            assert result is True
            assert token in _token_blacklist  # Full token used as identifier

    def test_is_token_revoked_with_jti(self):
        """Test checking if token is revoked by JTI."""
        jti = "test-jti-456"

        # Not revoked initially
        assert is_token_revoked(jti=jti) is False

        # Revoke it
        revoke_token(jti=jti)

        # Now it should be revoked
        assert is_token_revoked(jti=jti) is True

    def test_is_token_revoked_with_token(self):
        """Test checking if token is revoked by full token."""
        token = create_access_token("user123")

        # Not revoked initially
        assert is_token_revoked(token=token) is False

        # Revoke it
        revoke_token(token=token)

        # Now it should be revoked
        assert is_token_revoked(token=token) is True

    def test_is_token_revoked_no_params(self):
        """Test checking revocation with no parameters."""
        result = is_token_revoked()
        assert result is False

    def test_cleanup_blacklist(self):
        """Test cleaning up the blacklist."""
        # Add some tokens to blacklist
        _token_blacklist.add("token1")
        _token_blacklist.add("token2")
        _token_blacklist.add("token3")

        assert len(_token_blacklist) == 3

        # Cleanup
        count = cleanup_blacklist()

        assert count == 3
        assert len(_token_blacklist) == 0

    def test_blacklist_size_limit(self):
        """Test blacklist size limiting."""
        with patch(
            "pattern_stack.atoms.security.jwt.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.limits.token_jti_storage_limit = 5
            config.jwt.token_storage_prefix = "jwt_token:"
            config.limits.token_blacklist_ttl_seconds = 86400
            mock_config.return_value = config

            # Add tokens up to limit
            for i in range(5):
                _token_blacklist.add(f"token{i}")

            assert len(_token_blacklist) == 5

            # Adding one more should clear the blacklist first
            result = revoke_token(jti="token_overflow")

            assert result is True
            assert "token_overflow" in _token_blacklist
            # Old tokens should be cleared
            assert len(_token_blacklist) == 1

    def test_blacklist_spinlock(self):
        """Test spinlock mechanism for thread safety."""
        import threading

        with patch("pattern_stack.atoms.security.jwt._blacklist_lock", True):
            # Lock is held, should wait
            def unlock_after_delay():
                time.sleep(0.01)
                import pattern_stack.atoms.security.jwt as jwt_module

                jwt_module._blacklist_lock = False

            thread = threading.Thread(target=unlock_after_delay)
            thread.start()

            # This should wait for lock to be released
            result = revoke_token(jti="test-concurrent")
            thread.join()

            assert result is True
            assert "test-concurrent" in _token_blacklist

    def test_validate_token_with_revoked_token(self):
        """Test that validate_token checks blacklist."""
        # Create a real token first
        token = create_access_token("user123")

        # Validate it (should work)
        payload = validate_token(token, "access")
        assert payload is not None

        # Revoke it
        revoke_token(token=token)

        # Now validation should fail
        with patch(
            "pattern_stack.atoms.security.jwt.get_cached_auth_config"
        ) as mock_config:
            from pattern_stack.atoms.config.auth import AuthConfig

            config = AuthConfig()
            config.jwt.store_tokens = True
            mock_config.return_value = config

            payload = validate_token(token, "access")
            assert payload is None

    @patch("pattern_stack.atoms.security.jwt._get_redis_blacklist_client")
    def test_revoke_token_with_redis(self, mock_redis_client):
        """Test revoking token with Redis available."""
        # Mock Redis client
        redis_mock = MagicMock()
        mock_redis_client.return_value = redis_mock

        with patch(
            "pattern_stack.atoms.security.jwt.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.jwt.token_storage_prefix = "jwt_token:"
            config.limits.token_blacklist_ttl_seconds = 86400
            mock_config.return_value = config

            jti = "test-redis-jti"
            result = revoke_token(jti=jti)

            assert result is True
            # Should call Redis setex
            redis_mock.setex.assert_called_once_with(
                "jwt_token:blacklist:test-redis-jti", 86400, "revoked"
            )

    @patch("pattern_stack.atoms.security.jwt._get_redis_blacklist_client")
    def test_revoke_token_redis_failure(self, mock_redis_client):
        """Test fallback when Redis fails."""
        # Mock Redis client that fails
        redis_mock = MagicMock()
        redis_mock.setex.side_effect = Exception("Redis error")
        mock_redis_client.return_value = redis_mock

        jti = "test-redis-fail"
        result = revoke_token(jti=jti)

        # Should fall back to in-memory
        assert result is True
        assert jti in _token_blacklist

    @patch("pattern_stack.atoms.security.jwt._get_redis_blacklist_client")
    def test_is_token_revoked_with_redis(self, mock_redis_client):
        """Test checking revocation with Redis available."""
        # Mock Redis client
        redis_mock = MagicMock()
        redis_mock.exists.return_value = 1  # Token exists in blacklist
        mock_redis_client.return_value = redis_mock

        with patch(
            "pattern_stack.atoms.security.jwt.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.jwt.token_storage_prefix = "jwt_token:"
            mock_config.return_value = config

            jti = "test-redis-check"
            result = is_token_revoked(jti=jti)

            assert result is True
            redis_mock.exists.assert_called_once_with(
                "jwt_token:blacklist:test-redis-check"
            )

    @patch("pattern_stack.atoms.security.jwt._get_redis_blacklist_client")
    def test_is_token_revoked_redis_failure(self, mock_redis_client):
        """Test fallback when Redis check fails."""
        # Mock Redis client that fails
        redis_mock = MagicMock()
        redis_mock.exists.side_effect = Exception("Redis error")
        mock_redis_client.return_value = redis_mock

        # Add to in-memory blacklist
        _token_blacklist.add("test-fallback")

        result = is_token_revoked(jti="test-fallback")

        # Should fall back to in-memory check
        assert result is True

    def test_redis_blacklist_client_import_error(self):
        """Test handling when Redis is not installed."""
        import sys

        with patch.dict(sys.modules, {"redis": None}):
            from pattern_stack.atoms.security.jwt import _get_redis_blacklist_client

            client = _get_redis_blacklist_client()
            assert client is None

    def test_redis_blacklist_client_connection_error(self):
        """Test handling Redis connection errors."""
        # Skip if redis not installed
        try:
            import redis  # noqa: F401
        except ImportError:
            pytest.skip("Redis not installed")

        with patch("pattern_stack.atoms.config.settings.settings") as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_URL = "redis://localhost:6379"
            mock_settings.REDIS_TIMEOUT = 5

            with patch("redis.from_url", side_effect=Exception("Connection failed")):
                from pattern_stack.atoms.security.jwt import _get_redis_blacklist_client

                client = _get_redis_blacklist_client()
                assert client is None
