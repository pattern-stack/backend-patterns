"""Tests for decorators."""

import asyncio
import logging
import pytest
import time
from unittest.mock import Mock, patch

from pattern_stack.atoms.shared.decorators import (
    DecoratorError,
    ValidationError,
    RetryError,
    CacheStore,
    get_cache_store,
    set_cache_store,
    cached,
    retry,
    timed,
    validate,
    DecoratorChain,
    compose,
)


class TestCacheStore:
    """Test CacheStore class."""
    
    @pytest.fixture
    def cache_store(self):
        """Create fresh cache store for each test."""
        return CacheStore()
        
    def test_get_set(self, cache_store):
        """Test basic get/set operations."""
        cache_store.set("key1", "value1")
        cache_store.set("key2", {"nested": "data"})
        
        assert cache_store.get("key1") == "value1"
        assert cache_store.get("key2") == {"nested": "data"}
        assert cache_store.get("nonexistent") is None
        
    def test_ttl_expiration(self, cache_store):
        """Test TTL expiration."""
        cache_store.set("key", "value", ttl=0.1)
        
        assert cache_store.get("key") == "value"
        
        time.sleep(0.15)
        assert cache_store.get("key") is None
        
    def test_delete(self, cache_store):
        """Test deleting keys."""
        cache_store.set("key", "value")
        assert cache_store.get("key") == "value"
        
        cache_store.delete("key")
        assert cache_store.get("key") is None
        
    def test_clear(self, cache_store):
        """Test clearing cache."""
        cache_store.set("key1", "value1")
        cache_store.set("key2", "value2")
        
        assert cache_store.size() == 2
        
        cache_store.clear()
        assert cache_store.size() == 0
        assert cache_store.get("key1") is None
        
    def test_size(self, cache_store):
        """Test cache size."""
        assert cache_store.size() == 0
        
        cache_store.set("key1", "value1")
        assert cache_store.size() == 1
        
        cache_store.set("key2", "value2")
        assert cache_store.size() == 2


class TestCachedDecorator:
    """Test @cached decorator."""
    
    @pytest.fixture(autouse=True)
    def setup_cache(self):
        """Set up fresh cache for each test."""
        original_store = get_cache_store()
        set_cache_store(CacheStore())
        yield
        set_cache_store(original_store)
        
    def test_sync_function_caching(self):
        """Test caching synchronous function."""
        call_count = 0
        
        @cached()
        def expensive_function(x, y=10):
            nonlocal call_count
            call_count += 1
            return x + y
            
        # First call
        result1 = expensive_function(5)
        assert result1 == 15
        assert call_count == 1
        
        # Second call with same args - should use cache
        result2 = expensive_function(5)
        assert result2 == 15
        assert call_count == 1  # No additional call
        
        # Call with different args
        result3 = expensive_function(10)
        assert result3 == 20
        assert call_count == 2
        
    async def test_async_function_caching(self):
        """Test caching asynchronous function."""
        call_count = 0
        
        @cached()
        async def async_expensive_function(x):
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(0.01)
            return x * 2
            
        # First call
        result1 = await async_expensive_function(5)
        assert result1 == 10
        assert call_count == 1
        
        # Second call - should use cache
        result2 = await async_expensive_function(5)
        assert result2 == 10
        assert call_count == 1
        
    def test_ttl_expiration(self):
        """Test cache TTL expiration."""
        call_count = 0
        
        @cached(ttl=0.1)
        def function_with_ttl(x):
            nonlocal call_count
            call_count += 1
            return x
            
        # First call
        result1 = function_with_ttl(5)
        assert result1 == 5
        assert call_count == 1
        
        # Second call - should use cache
        result2 = function_with_ttl(5)
        assert result2 == 5
        assert call_count == 1
        
        # Wait for TTL to expire
        time.sleep(0.15)
        
        # Third call - should call function again
        result3 = function_with_ttl(5)
        assert result3 == 5
        assert call_count == 2
        
    def test_custom_key_function(self):
        """Test custom key generation function."""
        call_count = 0
        
        def custom_key(*args, **kwargs):
            return "custom_key"
            
        @cached(key_func=custom_key)
        def function_with_custom_key(x, y):
            nonlocal call_count
            call_count += 1
            return x + y
            
        # Different args but same custom key - should use cache
        result1 = function_with_custom_key(1, 2)
        result2 = function_with_custom_key(5, 10)
        
        assert result1 == 3
        assert result2 == 3  # Same cached result
        assert call_count == 1


class TestRetryDecorator:
    """Test @retry decorator."""
    
    def test_sync_function_success(self):
        """Test retry on successful function."""
        call_count = 0
        
        @retry(max_attempts=3)
        def successful_function():
            nonlocal call_count
            call_count += 1
            return "success"
            
        result = successful_function()
        assert result == "success"
        assert call_count == 1
        
    def test_sync_function_eventual_success(self):
        """Test retry until success."""
        call_count = 0
        
        @retry(max_attempts=3, delay=0.01)
        def eventually_successful():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("Not yet")
            return "success"
            
        result = eventually_successful()
        assert result == "success"
        assert call_count == 3
        
    def test_sync_function_max_attempts(self):
        """Test max attempts exceeded."""
        @retry(max_attempts=2, delay=0.01)
        def always_failing():
            raise ValueError("Always fails")
            
        with pytest.raises(RetryError):
            always_failing()
            
    async def test_async_function_retry(self):
        """Test retry with async function."""
        call_count = 0
        
        @retry(max_attempts=3, delay=0.01)
        async def async_eventually_successful():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("Not yet")
            await asyncio.sleep(0.01)
            return "async_success"
            
        result = await async_eventually_successful()
        assert result == "async_success"
        assert call_count == 2
        
    def test_exponential_backoff(self):
        """Test exponential backoff timing."""
        call_times = []
        
        @retry(max_attempts=3, delay=0.1, backoff=2.0)
        def failing_function():
            call_times.append(time.time())
            raise ValueError("Failed")
            
        with pytest.raises(RetryError):
            failing_function()
            
        # Should have 3 attempts
        assert len(call_times) == 3
        
        # Check delays are roughly exponential
        if len(call_times) >= 2:
            delay1 = call_times[1] - call_times[0]
            assert 0.08 <= delay1 <= 0.12  # ~0.1s ± tolerance
            
        if len(call_times) >= 3:
            delay2 = call_times[2] - call_times[1]
            assert 0.18 <= delay2 <= 0.22  # ~0.2s ± tolerance
            
    def test_specific_exceptions(self):
        """Test retrying only specific exceptions."""
        @retry(max_attempts=2, delay=0.01, exceptions=(ValueError,))
        def function_with_specific_exception():
            raise TypeError("Different exception")
            
        # Should not retry TypeError
        with pytest.raises(TypeError):
            function_with_specific_exception()
            
    def test_on_retry_callback(self):
        """Test on_retry callback."""
        retry_calls = []
        
        def on_retry(attempt, exception):
            retry_calls.append((attempt, str(exception)))
            
        @retry(max_attempts=3, delay=0.01, on_retry=on_retry)
        def failing_function():
            raise ValueError("Failed")
            
        with pytest.raises(RetryError):
            failing_function()
            
        assert len(retry_calls) == 2  # 2 retries for 3 attempts
        assert retry_calls[0] == (1, "Failed")
        assert retry_calls[1] == (2, "Failed")


class TestTimedDecorator:
    """Test @timed decorator."""
    
    def test_sync_function_timing(self, caplog):
        """Test timing synchronous function."""
        @timed(log_level=logging.INFO)
        def slow_function():
            time.sleep(0.05)
            return "result"
            
        with caplog.at_level(logging.INFO):
            result = slow_function()
            
        assert result == "result"
        assert "slow_function executed in" in caplog.text
        
    async def test_async_function_timing(self, caplog):
        """Test timing asynchronous function."""
        @timed(log_level=logging.INFO)
        async def async_slow_function():
            await asyncio.sleep(0.05)
            return "async_result"
            
        with caplog.at_level(logging.INFO):
            result = await async_slow_function()
            
        assert result == "async_result"
        assert "async_slow_function executed in" in caplog.text
        
    def test_include_args(self, caplog):
        """Test including arguments in log."""
        @timed(include_args=True, log_level=logging.INFO)
        def function_with_args(x, y=10):
            return x + y
            
        with caplog.at_level(logging.INFO):
            function_with_args(5, y=15)
            
        assert "args=(5,)" in caplog.text
        assert "kwargs={'y': 15}" in caplog.text
        
    def test_threshold_filtering(self, caplog):
        """Test threshold-based filtering."""
        @timed(threshold=0.1, log_level=logging.INFO)
        def fast_function():
            time.sleep(0.01)  # Below threshold
            return "result"
            
        @timed(threshold=0.01, log_level=logging.INFO)
        def slow_function():
            time.sleep(0.05)  # Above threshold
            return "result"
            
        with caplog.at_level(logging.INFO):
            fast_function()
            slow_function()
            
        # Only slow_function should be logged
        logs = caplog.text
        assert "fast_function executed" not in logs
        assert "slow_function executed" in logs


class TestValidateDecorator:
    """Test @validate decorator."""
    
    def test_sync_validation_success(self):
        """Test successful validation."""
        def positive_validator(x):
            return x > 0
            
        @validate(positive_validator)
        def validated_function(x):
            return x * 2
            
        result = validated_function(5)
        assert result == 10
        
    def test_sync_validation_failure(self):
        """Test validation failure."""
        def positive_validator(x):
            return x > 0
            
        @validate(positive_validator)
        def validated_function(x):
            return x * 2
            
        with pytest.raises(ValidationError):
            validated_function(-5)
            
    async def test_async_validation(self):
        """Test async validation."""
        async def async_validator(x):
            await asyncio.sleep(0.01)
            return x > 0
            
        @validate(async_validator)
        async def async_validated_function(x):
            return x * 2
            
        result = await async_validated_function(5)
        assert result == 10
        
        with pytest.raises(ValidationError):
            await async_validated_function(-5)
            
    def test_multiple_validators(self):
        """Test multiple validators."""
        def positive_validator(x):
            return x > 0
            
        def even_validator(x):
            return x % 2 == 0
            
        @validate(positive_validator, even_validator)
        def validated_function(x):
            return x
            
        # Should pass both validators
        result = validated_function(4)
        assert result == 4
        
        # Should fail first validator
        with pytest.raises(ValidationError):
            validated_function(-2)
            
        # Should fail second validator
        with pytest.raises(ValidationError):
            validated_function(3)
            
    def test_validation_no_raise(self, caplog):
        """Test validation without raising exception."""
        def failing_validator(x):
            return False
            
        @validate(failing_validator, raise_on_fail=False)
        def validated_function(x):
            return x
            
        with caplog.at_level(logging.WARNING):
            result = validated_function(5)
            
        assert result is None  # Should return None on validation failure
        assert "Validation failed" in caplog.text
        
    def test_custom_error_message(self):
        """Test custom error message."""
        def failing_validator(x):
            return False
            
        @validate(failing_validator, error_message="Custom error message")
        def validated_function(x):
            return x
            
        with pytest.raises(ValidationError, match="Custom error message"):
            validated_function(5)


class TestDecoratorChain:
    """Test DecoratorChain for composability."""
    
    @pytest.fixture(autouse=True)
    def setup_cache(self):
        """Set up fresh cache for each test."""
        original_store = get_cache_store()
        set_cache_store(CacheStore())
        yield
        set_cache_store(original_store)
        
    def test_chain_composition(self, caplog):
        """Test chaining multiple decorators."""
        call_count = 0
        
        def positive_validator(x):
            return x > 0
            
        def base_function(x):
            nonlocal call_count
            call_count += 1
            time.sleep(0.01)
            return x * 2
            
        # Chain decorators
        decorated = (DecoratorChain(base_function)
                    .validate(positive_validator)
                    .cached(ttl=60)
                    .timed(log_level=logging.INFO)
                    .retry(max_attempts=2)
                    .build())
                    
        with caplog.at_level(logging.INFO):
            # First call
            result1 = decorated(5)
            assert result1 == 10
            assert call_count == 1
            
            # Second call - should use cache
            result2 = decorated(5)
            assert result2 == 10
            assert call_count == 1  # No additional call due to caching
            
        # Should have timing logs
        assert "executed in" in caplog.text
        
        # Validation should prevent negative inputs
        with pytest.raises(ValidationError):
            decorated(-5)


class TestComposeFunction:
    """Test compose function for decorator composition."""
    
    def test_compose_decorators(self):
        """Test composing decorators."""
        call_count = 0
        
        def counting_decorator(func):
            def wrapper(*args, **kwargs):
                nonlocal call_count
                call_count += 1
                return func(*args, **kwargs)
            return wrapper
            
        def doubling_decorator(func):
            def wrapper(*args, **kwargs):
                result = func(*args, **kwargs)
                return result * 2
            return wrapper
            
        @compose(counting_decorator, doubling_decorator)
        def base_function(x):
            return x
            
        result = base_function(5)
        assert result == 10  # 5 * 2
        assert call_count == 1
        
    def test_decorator_order(self):
        """Test decorator application order."""
        def add_prefix(prefix):
            def decorator(func):
                def wrapper(*args, **kwargs):
                    result = func(*args, **kwargs)
                    return f"{prefix}_{result}"
                return wrapper
            return decorator
            
        @compose(add_prefix("first"), add_prefix("second"))
        def base_function():
            return "base"
            
        # Decorators applied bottom-up: second, then first
        result = base_function()
        assert result == "first_second_base"