"""Redis cache backend (JSON-only) implementing CacheBase.

- Stores values as JSON strings (decode_responses=True for str I/O)
- TTL in seconds via EX
- Namespacing via global prefix + namespace: "cache:{namespace}:{key}"
- clear(namespace) uses SCAN + UNLINK in batches; clear(None) guarded by setting
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from types import TracebackType

from pattern_stack.atoms.cache.base import CacheBase
from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)

_GLOBAL_PREFIX = "cache:"


class RedisCache(CacheBase):
    """Redis-backed cache using redis.asyncio client."""

    def __init__(self, url: str | None = None, enable_metrics: bool = False) -> None:
        super().__init__()
        settings = get_settings()
        self._url = url or settings.REDIS_URL
        if not self._url:
            raise ValueError("RedisCache requires REDIS_URL")

        # Initialize metrics if enabled
        if enable_metrics:
            from pattern_stack.atoms.cache.metrics import CacheMetrics

            self.metrics = CacheMetrics()

        try:
            from redis.asyncio import Redis
        except Exception as exc:  # pragma: no cover - import failure
            raise RuntimeError("redis>=5 is required for Redis backend") from exc

        # decode_responses=True -> str in/out simplifies JSON handling
        self._redis = Redis.from_url(
            self._url,
            decode_responses=True,
            socket_timeout=getattr(settings, "REDIS_TIMEOUT", 5),
            max_connections=getattr(settings, "REDIS_MAX_CONNECTIONS", 20),
        )

    def _full_key(self, key: str, namespace: str) -> str:
        return f"{_GLOBAL_PREFIX}{namespace}:{key}"

    async def get(self, key: str, namespace: str = "default") -> Any | None:
        full = self._full_key(key, namespace)
        try:
            raw = await self._redis.get(full)
        except Exception as e:
            logger.warning(f"Redis GET failed for {full}: {e}")
            raise
        if raw is None:
            if self.metrics:
                self.metrics.increment_miss()
            return None
        try:
            result = json.loads(raw)
            if self.metrics:
                self.metrics.increment_hit()
            return result
        except Exception as e:
            logger.warning(f"JSON decode failed for {full}: {e}")
            # Treat as miss if corrupt
            if self.metrics:
                self.metrics.increment_miss()
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
        namespace: str = "default",
    ) -> None:
        settings = get_settings()
        ttl_seconds = int(
            ttl if ttl is not None else getattr(settings, "CACHE_TTL_DEFAULT", 300)
        )
        full = self._full_key(key, namespace)
        try:
            payload = json.dumps(value, ensure_ascii=False)
        except Exception as e:
            raise TypeError(
                f"Value for key '{key}' is not JSON-serializable; store JSON-safe values only"
            ) from e
        try:
            await self._redis.set(full, payload, ex=ttl_seconds)
            if self.metrics:
                self.metrics.increment_set()
        except Exception as e:
            logger.warning(f"Redis SET failed for {full}: {e}")
            raise

    async def delete(self, key: str, namespace: str = "default") -> bool:
        full = self._full_key(key, namespace)
        try:
            removed = await self._redis.delete(full)
            result = bool(removed)
            if result and self.metrics:
                self.metrics.increment_delete()
            return result
        except Exception as e:
            logger.warning(f"Redis DELETE failed for {full}: {e}")
            raise

    async def clear(self, namespace: str | None = None) -> None:
        settings = get_settings()
        if namespace is None:
            if not getattr(settings, "CACHE_ALLOW_GLOBAL_CLEAR", False):
                raise PermissionError(
                    "Global cache clear is disabled. Set CACHE_ALLOW_GLOBAL_CLEAR=True to enable."
                )
            # Use FLUSHDB explicitly when allowed
            try:
                await self._redis.flushdb()
                return
            except Exception as e:
                logger.warning(f"Redis FLUSHDB failed: {e}")
                raise

        pattern = f"{_GLOBAL_PREFIX}{namespace}:*"
        # SCAN and UNLINK in batches to avoid blocking
        try:
            # Using async scan_iter yields keys in chunks
            keys_iter = self._redis.scan_iter(match=pattern, count=1000)
            batch: list[str] = []
            async for k in keys_iter:
                batch.append(k)
                if len(batch) >= 500:
                    await self._redis.unlink(*batch)
                    batch.clear()
            if batch:
                await self._redis.unlink(*batch)
        except Exception as e:
            logger.warning(f"Redis namespace clear failed for pattern {pattern}: {e}")
            raise

    async def _ping(self) -> bool:
        try:
            pong = await self._redis.ping()
            return bool(pong)
        except Exception:
            return False

    async def close(self) -> None:
        """Close Redis connection pool cleanly."""
        try:
            await self._redis.close()
        except Exception as e:
            logger.warning(f"Error closing Redis connection: {e}")

    async def health_check(self) -> bool:
        """Check Redis connectivity with PING command.

        Returns:
            True if Redis is accessible, False otherwise.
        """
        return await self._ping()

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit async context manager, closing Redis connection."""
        await self.close()
        logger.debug("RedisCache: Closed connection on context exit")
