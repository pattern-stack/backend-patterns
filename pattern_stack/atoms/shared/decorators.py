"""Common decorators for Pattern Stack framework.

Provides composable decorators for caching, retry logic, timing, and validation.
"""

import asyncio
import functools
import hashlib
import inspect
import logging
import time
from typing import Any, Callable, Dict, Optional, TypeVar, Union
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

T = TypeVar("T")
F = TypeVar("F", bound=Callable[..., Any])


class DecoratorError(Exception):
    """Base exception for decorator-related errors."""
    pass


class ValidationError(DecoratorError):
    """Input validation errors."""
    pass


class RetryError(DecoratorError):
    """Retry logic errors."""
    pass


class CacheStore:
    """Simple in-memory cache store with TTL support."""
    
    def __init__(self):
        self._cache: Dict[str, Dict[str, Any]] = {}
        
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        if key not in self._cache:
            return None
            
        entry = self._cache[key]
        
        # Check TTL
        if entry.get("expires_at") and datetime.now(timezone.utc) > entry["expires_at"]:
            del self._cache[key]
            return None
            
        return entry["value"]
        
    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """Set value in cache with optional TTL."""
        entry = {"value": value}
        
        if ttl:
            entry["expires_at"] = datetime.now(timezone.utc) + timedelta(seconds=ttl)
            
        self._cache[key] = entry
        
    def delete(self, key: str) -> None:
        """Delete key from cache."""
        self._cache.pop(key, None)
        
    def clear(self) -> None:
        """Clear entire cache."""
        self._cache.clear()
        
    def size(self) -> int:
        """Get cache size."""
        return len(self._cache)


# Global cache instance
_cache_store = CacheStore()


def get_cache_store() -> CacheStore:
    """Get the global cache store."""
    return _cache_store


def set_cache_store(store: CacheStore) -> None:
    """Set the global cache store."""
    global _cache_store
    _cache_store = store


def _generate_cache_key(func: Callable, args: tuple, kwargs: dict) -> str:
    """Generate cache key from function and arguments."""
    # Create a deterministic key from function name and arguments
    key_parts = [func.__module__, func.__name__]
    
    # Add args
    for arg in args:
        if hasattr(arg, "__dict__"):
            # For objects, use their string representation
            key_parts.append(str(arg))
        else:
            key_parts.append(repr(arg))
            
    # Add kwargs (sorted for consistency)
    for k, v in sorted(kwargs.items()):
        key_parts.append(f"{k}={repr(v)}")
        
    key_string = "|".join(key_parts)
    return hashlib.md5(key_string.encode()).hexdigest()


def cached(ttl: Optional[float] = None, key_func: Optional[Callable] = None) -> Callable[[F], F]:
    """Cache function results with optional TTL.
    
    Args:
        ttl: Time to live in seconds
        key_func: Custom key generation function
        
    Returns:
        Decorated function
    """
    def decorator(func: F) -> F:
        cache_store = get_cache_store()
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Generate cache key
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                cache_key = _generate_cache_key(func, args, kwargs)
                
            # Try to get from cache
            cached_result = cache_store.get(cache_key)
            if cached_result is not None:
                logger.debug(f"Cache hit for {func.__name__}:{cache_key}")
                return cached_result
                
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache_store.set(cache_key, result, ttl)
            logger.debug(f"Cached result for {func.__name__}:{cache_key}")
            return result
            
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Generate cache key
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                cache_key = _generate_cache_key(func, args, kwargs)
                
            # Try to get from cache
            cached_result = cache_store.get(cache_key)
            if cached_result is not None:
                logger.debug(f"Cache hit for {func.__name__}:{cache_key}")
                return cached_result
                
            # Execute function and cache result
            result = await func(*args, **kwargs)
            cache_store.set(cache_key, result, ttl)
            logger.debug(f"Cached result for {func.__name__}:{cache_key}")
            return result
            
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
            
    return decorator


def retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,),
    on_retry: Optional[Callable[[int, Exception], None]] = None,
) -> Callable[[F], F]:
    """Retry function execution with exponential backoff.
    
    Args:
        max_attempts: Maximum number of attempts
        delay: Initial delay between attempts
        backoff: Backoff multiplier
        exceptions: Exceptions to retry on
        on_retry: Callback function called on retry
        
    Returns:
        Decorated function
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_attempts - 1:
                        # Last attempt, re-raise exception
                        break
                        
                    if on_retry:
                        on_retry(attempt + 1, e)
                        
                    logger.warning(
                        f"Attempt {attempt + 1}/{max_attempts} failed for {func.__name__}: {e}"
                    )
                    
                    time.sleep(current_delay)
                    current_delay *= backoff
                    
            raise RetryError(
                f"Function {func.__name__} failed after {max_attempts} attempts"
            ) from last_exception
            
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_attempts - 1:
                        # Last attempt, re-raise exception
                        break
                        
                    if on_retry:
                        if asyncio.iscoroutinefunction(on_retry):
                            await on_retry(attempt + 1, e)
                        else:
                            on_retry(attempt + 1, e)
                            
                    logger.warning(
                        f"Attempt {attempt + 1}/{max_attempts} failed for {func.__name__}: {e}"
                    )
                    
                    await asyncio.sleep(current_delay)
                    current_delay *= backoff
                    
            raise RetryError(
                f"Function {func.__name__} failed after {max_attempts} attempts"
            ) from last_exception
            
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
            
    return decorator


def timed(
    log_level: int = logging.INFO,
    include_args: bool = False,
    threshold: Optional[float] = None,
) -> Callable[[F], F]:
    """Time function execution and log performance metrics.
    
    Args:
        log_level: Logging level for timing info
        include_args: Include function arguments in log
        threshold: Only log if execution time exceeds threshold
        
    Returns:
        Decorated function
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.perf_counter()
            
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                end_time = time.perf_counter()
                execution_time = end_time - start_time
                
                if threshold is None or execution_time >= threshold:
                    log_msg = f"{func.__name__} executed in {execution_time:.4f}s"
                    
                    if include_args:
                        log_msg += f" with args={args}, kwargs={kwargs}"
                        
                    logger.log(log_level, log_msg, extra={"execution_time": execution_time})
                    
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.perf_counter()
            
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                end_time = time.perf_counter()
                execution_time = end_time - start_time
                
                if threshold is None or execution_time >= threshold:
                    log_msg = f"{func.__name__} executed in {execution_time:.4f}s"
                    
                    if include_args:
                        log_msg += f" with args={args}, kwargs={kwargs}"
                        
                    logger.log(log_level, log_msg, extra={"execution_time": execution_time})
                    
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
            
    return decorator


def validate(
    *validators: Callable[..., bool],
    raise_on_fail: bool = True,
    error_message: Optional[str] = None,
) -> Callable[[F], F]:
    """Validate function inputs using provided validators.
    
    Args:
        *validators: Validator functions that take the same args as decorated function
        raise_on_fail: Whether to raise exception on validation failure
        error_message: Custom error message
        
    Returns:
        Decorated function
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            for validator in validators:
                try:
                    if not validator(*args, **kwargs):
                        msg = error_message or f"Validation failed for {func.__name__}"
                        if raise_on_fail:
                            raise ValidationError(msg)
                        else:
                            logger.warning(msg)
                            return None
                except Exception as e:
                    msg = error_message or f"Validation error for {func.__name__}: {e}"
                    if raise_on_fail:
                        raise ValidationError(msg) from e
                    else:
                        logger.warning(msg)
                        return None
                        
            return func(*args, **kwargs)
            
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            for validator in validators:
                try:
                    if asyncio.iscoroutinefunction(validator):
                        result = await validator(*args, **kwargs)
                    else:
                        result = validator(*args, **kwargs)
                        
                    if not result:
                        msg = error_message or f"Validation failed for {func.__name__}"
                        if raise_on_fail:
                            raise ValidationError(msg)
                        else:
                            logger.warning(msg)
                            return None
                except Exception as e:
                    msg = error_message or f"Validation error for {func.__name__}: {e}"
                    if raise_on_fail:
                        raise ValidationError(msg) from e
                    else:
                        logger.warning(msg)
                        return None
                        
            return await func(*args, **kwargs)
            
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
            
    return decorator


# Composability helpers
class DecoratorChain:
    """Helper class for composing decorators in a readable way."""
    
    def __init__(self, func: Callable):
        self.func = func
        
    def cached(self, ttl: Optional[float] = None, key_func: Optional[Callable] = None) -> "DecoratorChain":
        """Add caching to the chain."""
        self.func = cached(ttl=ttl, key_func=key_func)(self.func)
        return self
        
    def retry(
        self,
        max_attempts: int = 3,
        delay: float = 1.0,
        backoff: float = 2.0,
        exceptions: tuple = (Exception,),
        on_retry: Optional[Callable] = None,
    ) -> "DecoratorChain":
        """Add retry logic to the chain."""
        self.func = retry(
            max_attempts=max_attempts,
            delay=delay,
            backoff=backoff,
            exceptions=exceptions,
            on_retry=on_retry,
        )(self.func)
        return self
        
    def timed(
        self,
        log_level: int = logging.INFO,
        include_args: bool = False,
        threshold: Optional[float] = None,
    ) -> "DecoratorChain":
        """Add timing to the chain."""
        self.func = timed(
            log_level=log_level,
            include_args=include_args,
            threshold=threshold,
        )(self.func)
        return self
        
    def validate(
        self,
        *validators: Callable[..., bool],
        raise_on_fail: bool = True,
        error_message: Optional[str] = None,
    ) -> "DecoratorChain":
        """Add validation to the chain."""
        self.func = validate(
            *validators,
            raise_on_fail=raise_on_fail,
            error_message=error_message,
        )(self.func)
        return self
        
    def build(self) -> Callable:
        """Build the final decorated function."""
        return self.func


def compose(*decorators) -> Callable[[F], F]:
    """Compose multiple decorators in the order provided.
    
    Args:
        *decorators: Decorators to compose
        
    Returns:
        Composed decorator
    """
    def decorator(func: F) -> F:
        result = func
        # Apply decorators in reverse order (bottom-up)
        for dec in reversed(decorators):
            result = dec(result)
        return result
    return decorator