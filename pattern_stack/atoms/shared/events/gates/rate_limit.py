"""Rate limiting gate for GatedEventBus.

Provides sliding window rate limiting for events.
"""

from collections import defaultdict
from collections.abc import Callable
from time import time

from pattern_stack.atoms.shared.events.bus import Event
from pattern_stack.atoms.shared.events.gated import Gate, GateResult


class RateLimitGate(Gate):
    """Throttle events by key with sliding window.

    Uses a sliding window algorithm to enforce rate limits.
    Events are keyed by a user-provided function (e.g., user_id, ip_address).

    Example:
        # Rate limit per user: 100 requests per minute
        gate = RateLimitGate(
            key_fn=lambda e: e.user_id,
            limit=100,
            window_seconds=60,
        )
        bus.add_gate(gate, priority=80)

        # Rate limit per API endpoint: 1000 requests per second
        gate = RateLimitGate(
            key_fn=lambda e: e.endpoint,
            limit=1000,
            window_seconds=1,
        )

    Attributes:
        key_fn: Function to extract rate limit key from event
        limit: Maximum events per window
        window_seconds: Sliding window size in seconds
    """

    def __init__(
        self,
        key_fn: Callable[[Event], str],
        limit: int = 60,
        window_seconds: int = 60,
        name: str = "rate_limit",
    ):
        """Initialize RateLimitGate.

        Args:
            key_fn: Function to extract rate limit key from event
            limit: Maximum events per window (default: 60)
            window_seconds: Sliding window size in seconds (default: 60)
            name: Unique identifier for this gate (default: "rate_limit")
        """
        self._key_fn = key_fn
        self._limit = limit
        self._window = window_seconds
        self._name = name
        self._calls: dict[str, list[float]] = defaultdict(list)

    @property
    def name(self) -> str:
        return self._name

    async def check(self, event: Event) -> GateResult:
        """Check rate limit for event.

        Uses sliding window: counts events within the last window_seconds.
        """
        key = self._key_fn(event)
        now = time()
        cutoff = now - self._window

        # Clean old entries
        self._calls[key] = [t for t in self._calls[key] if t > cutoff]

        if len(self._calls[key]) >= self._limit:
            return GateResult.BLOCK

        self._calls[key].append(now)
        return GateResult.ALLOW

    def get_block_reason(self, event: Event) -> str:
        key = self._key_fn(event)
        return f"Rate limit exceeded for {key!r} ({self._limit}/{self._window}s)"

    def reset(self, key: str | None = None) -> None:
        """Reset rate limit state.

        Args:
            key: Specific key to reset. If None, resets all.
        """
        if key is None:
            self._calls.clear()
        elif key in self._calls:
            del self._calls[key]

    def get_remaining(self, key: str) -> int:
        """Get remaining requests for a key.

        Args:
            key: The rate limit key

        Returns:
            Number of remaining requests in current window
        """
        now = time()
        cutoff = now - self._window
        current_calls = [t for t in self._calls.get(key, []) if t > cutoff]
        return max(0, self._limit - len(current_calls))

    def cleanup(self) -> int:
        """Remove inactive keys with no recent activity.

        Call periodically to prevent unbounded memory growth in long-running
        applications with many unique keys.

        Returns:
            Number of keys removed
        """
        now = time()
        cutoff = now - self._window
        inactive_keys = [
            k
            for k, timestamps in self._calls.items()
            if not timestamps or all(t <= cutoff for t in timestamps)
        ]
        for key in inactive_keys:
            del self._calls[key]
        return len(inactive_keys)

    def get_tracked_key_count(self) -> int:
        """Get number of keys currently being tracked.

        Useful for monitoring memory usage.

        Returns:
            Number of keys in the internal tracking dict
        """
        return len(self._calls)
