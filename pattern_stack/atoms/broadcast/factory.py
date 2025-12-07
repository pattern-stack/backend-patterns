"""Factory for selecting and configuring the broadcast backend.

This mirrors the pattern used by atoms/cache/factory.py:
- Lazy, settings-driven backend selection
- Singleton instance with reset() helper for tests
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from pattern_stack.atoms.broadcast.base import BroadcastBackend

logger = get_logger(__name__)

_broadcast_instance: BroadcastBackend | None = None


def get_broadcast() -> BroadcastBackend:
    """Get the configured broadcast backend instance (singleton).

    Backend selection is based on BROADCAST_BACKEND setting:
    - "memory": In-memory backend (default, suitable for dev/test)
    - "redis": Redis pub/sub backend (requires REDIS_URL)
    - "noop": Disabled/no-op backend

    Returns:
        Configured broadcast backend instance
    """
    global _broadcast_instance

    if _broadcast_instance is None:
        settings = get_settings()
        backend = getattr(settings, "BROADCAST_BACKEND", "memory")
        channel_prefix = getattr(settings, "BROADCAST_CHANNEL_PREFIX", "sync")

        logger.info(f"Initializing broadcast backend: {backend}")

        if backend == "redis":
            redis_url = getattr(settings, "REDIS_URL", None)
            if not redis_url:
                logger.warning(
                    "Redis broadcast backend requested but REDIS_URL not set, "
                    "falling back to memory backend"
                )
                from pattern_stack.atoms.broadcast.backends.memory import (
                    MemoryBroadcastBackend,
                )

                _broadcast_instance = MemoryBroadcastBackend()
            else:
                from pattern_stack.atoms.broadcast.backends.redis import (
                    RedisBroadcastBackend,
                )

                _broadcast_instance = RedisBroadcastBackend(
                    redis_url=redis_url,
                    channel_prefix=channel_prefix,
                )

        elif backend == "noop":
            from pattern_stack.atoms.broadcast.backends.noop import (
                NoopBroadcastBackend,
            )

            _broadcast_instance = NoopBroadcastBackend()

        else:
            # Default to memory backend
            from pattern_stack.atoms.broadcast.backends.memory import (
                MemoryBroadcastBackend,
            )

            _broadcast_instance = MemoryBroadcastBackend()

        logger.info("Broadcast backend initialized")

    return _broadcast_instance


def reset_broadcast() -> None:
    """Reset broadcast backend instance (primarily for testing)."""
    global _broadcast_instance
    _broadcast_instance = None
