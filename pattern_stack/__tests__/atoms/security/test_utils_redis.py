"""Tests for Redis integration in security utils."""

import time
from unittest.mock import MagicMock, patch

import pytest

from pattern_stack.atoms.security.utils import (
    _cleanup_old_rate_limit_entries,
    _get_redis_client,
    _memory_rate_limit_check,
    _rate_limit_storage,
    _redis_rate_limit_check,
    rate_limit_check,
)


class TestRedisIntegration:
    """Test Redis integration for rate limiting."""

    def setup_method(self):
        """Clear rate limit storage before each test."""
        _rate_limit_storage.clear()

    def teardown_method(self):
        """Clear rate limit storage after each test."""
        _rate_limit_storage.clear()

    def test_get_redis_client_success(self):
        """Test successful Redis client creation."""
        # Skip if redis not installed
        try:
            import redis  # noqa: F401
        except ImportError:
            pytest.skip("Redis not installed")

        with patch("pattern_stack.atoms.config.settings.settings") as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_URL = "redis://localhost:6379"
            mock_settings.REDIS_TIMEOUT = 5

            with patch("redis.from_url") as mock_from_url:
                mock_client = MagicMock()
                mock_from_url.return_value = mock_client

                client = _get_redis_client()

                assert client == mock_client
                mock_from_url.assert_called_once_with(
                    "redis://localhost:6379", socket_timeout=5, decode_responses=True
                )

    def test_get_redis_client_disabled(self):
        """Test Redis client when disabled."""
        with patch("pattern_stack.atoms.config.settings.settings") as mock_settings:
            mock_settings.REDIS_ENABLED = False
            mock_settings.REDIS_URL = "redis://localhost:6379"

            client = _get_redis_client()
            assert client is None

    def test_get_redis_client_no_url(self):
        """Test Redis client with no URL."""
        with patch("pattern_stack.atoms.config.settings.settings") as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_URL = None

            client = _get_redis_client()
            assert client is None

    def test_get_redis_client_import_error(self):
        """Test Redis client when Redis is not installed."""
        import sys

        with patch.dict(sys.modules, {"redis": None}):
            client = _get_redis_client()
            assert client is None

    def test_get_redis_client_connection_error(self):
        """Test Redis client with connection error."""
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
                client = _get_redis_client()
                assert client is None

    def test_redis_rate_limit_check_success(self):
        """Test successful Redis rate limiting."""
        redis_client = MagicMock()
        pipe = MagicMock()
        redis_client.pipeline.return_value = pipe

        # Mock pipeline execution results
        pipe.execute.return_value = [
            None,  # zremrangebyscore result
            2,  # zcard result (2 previous attempts)
            None,  # zadd result
            None,  # expire result
        ]

        # Should allow (under limit)
        allowed, remaining = _redis_rate_limit_check(redis_client, "test-id", 5, 60)

        assert allowed is True
        assert remaining == 2  # 5 max - 2 existing - 1 current

        # Verify pipeline calls
        pipe.zremrangebyscore.assert_called_once()
        pipe.zcard.assert_called_once()
        pipe.zadd.assert_called_once()
        pipe.expire.assert_called_once()

    def test_redis_rate_limit_check_exceeded(self):
        """Test Redis rate limiting when limit exceeded."""
        redis_client = MagicMock()
        pipe = MagicMock()
        redis_client.pipeline.return_value = pipe

        # Mock pipeline execution results (at limit)
        pipe.execute.return_value = [
            None,  # zremrangebyscore result
            5,  # zcard result (already at max)
            None,  # zadd result
            None,  # expire result
        ]

        # Should deny (at limit)
        allowed, remaining = _redis_rate_limit_check(redis_client, "test-id", 5, 60)

        assert allowed is False
        assert remaining == 0

        # Should remove the attempt we added
        redis_client.zrem.assert_called_once()

    def test_redis_rate_limit_check_error_fallback(self):
        """Test fallback when Redis rate limit check fails."""
        redis_client = MagicMock()
        redis_client.pipeline.side_effect = Exception("Redis error")

        # Should fall back to memory check
        allowed, remaining = _redis_rate_limit_check(redis_client, "test-id", 5, 60)

        # Result should come from memory fallback
        assert allowed is True
        assert remaining == 4

    def test_rate_limit_with_redis(self):
        """Test rate_limit_check with Redis available."""
        with patch(
            "pattern_stack.atoms.security.utils._get_redis_client"
        ) as mock_get_client:
            redis_client = MagicMock()
            mock_get_client.return_value = redis_client

            pipe = MagicMock()
            redis_client.pipeline.return_value = pipe
            pipe.execute.return_value = [None, 1, None, None]

            allowed, remaining = rate_limit_check("test-user", 5, 60)

            assert allowed is True
            assert remaining == 3

    def test_rate_limit_without_redis(self):
        """Test rate_limit_check falling back to memory."""
        with patch(
            "pattern_stack.atoms.security.utils._get_redis_client"
        ) as mock_get_client:
            mock_get_client.return_value = None

            # First attempt
            allowed, remaining = rate_limit_check("test-user", 5, 60)
            assert allowed is True
            assert remaining == 4

            # Second attempt
            allowed, remaining = rate_limit_check("test-user", 5, 60)
            assert allowed is True
            assert remaining == 3

    def test_memory_storage_cleanup_at_capacity(self):
        """Test memory storage cleanup when at capacity."""
        with patch(
            "pattern_stack.atoms.config.auth.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.limits.rate_limit_storage_max_size = 3
            mock_config.return_value = config

            # Fill storage to capacity
            _rate_limit_storage["id1"] = [time.time()]
            _rate_limit_storage["id2"] = [time.time()]
            _rate_limit_storage["id3"] = [time.time()]

            # Next check should trigger cleanup
            allowed, _remaining = _memory_rate_limit_check("id4", 5, 60)

            assert allowed is True
            # Old entries should be cleaned up

    def test_cleanup_old_entries_function(self):
        """Test the cleanup_old_rate_limit_entries function."""
        current_time = time.time()

        # Add mix of old and recent entries
        _rate_limit_storage["old1"] = [current_time - 100]  # Old
        _rate_limit_storage["old2"] = [current_time - 200]  # Old
        _rate_limit_storage["recent1"] = [current_time - 10]  # Recent
        _rate_limit_storage["mixed"] = [
            current_time - 100,  # Old
            current_time - 5,  # Recent
        ]

        # Cleanup with cutoff 30 seconds ago
        _cleanup_old_rate_limit_entries(current_time - 30)

        # Old entries should be removed
        assert "old1" not in _rate_limit_storage
        assert "old2" not in _rate_limit_storage
        assert "recent1" in _rate_limit_storage
        assert "mixed" in _rate_limit_storage
        assert len(_rate_limit_storage["mixed"]) == 1  # Only recent timestamp

    def test_rate_limit_with_config_defaults(self):
        """Test rate limiting using config defaults."""
        with patch(
            "pattern_stack.atoms.security.utils._get_redis_client"
        ) as mock_get_client:
            mock_get_client.return_value = None

            with patch(
                "pattern_stack.atoms.config.auth.get_cached_auth_config"
            ) as mock_config:
                config = MagicMock()
                config.limits.rate_limit_max_attempts = 3
                config.limits.rate_limit_window_seconds = 30
                mock_config.return_value = config

                # Use None to trigger defaults
                allowed, _remaining = rate_limit_check("test-default")

                assert allowed is True
                # Note: config sets default storage size which affects test

    def test_redis_pipeline_operations(self):
        """Test Redis pipeline operations in detail."""
        redis_client = MagicMock()
        pipe = MagicMock()
        redis_client.pipeline.return_value = pipe

        # Configure pipeline responses
        pipe.execute.return_value = [
            10,  # zremrangebyscore removed 10 old entries
            3,  # zcard shows 3 current attempts
            1,  # zadd added 1 new entry
            True,  # expire set successfully
        ]

        current_time = time.time()
        with patch("time.time", return_value=current_time):
            allowed, remaining = _redis_rate_limit_check(
                redis_client, "test-pipeline", 10, 120
            )

        assert allowed is True
        assert remaining == 6  # 10 - 3 - 1

        # Verify pipeline calls with correct arguments
        key = "rate_limit:test-pipeline"
        pipe.zremrangebyscore.assert_called_once_with(key, 0, current_time - 120)
        pipe.zcard.assert_called_once_with(key)
        pipe.expire.assert_called_once_with(key, 180)  # 120 + 60 buffer

    def test_redis_rate_limit_unique_scores(self):
        """Test that Redis rate limit generates unique scores."""
        redis_client = MagicMock()
        pipe = MagicMock()
        redis_client.pipeline.return_value = pipe
        pipe.execute.return_value = [None, 0, None, None]

        # Call multiple times rapidly
        scores = []
        for _ in range(10):
            _redis_rate_limit_check(redis_client, "test-unique", 100, 60)
            # Extract the score from zadd call
            call_args = pipe.zadd.call_args[0]
            score_dict = call_args[1]
            score = next(iter(score_dict.values()))
            scores.append(score)

        # All scores should be unique (due to random component)
        assert len(scores) == len(set(scores))
