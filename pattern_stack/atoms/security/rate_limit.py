"""Rate limiting for API endpoints.

This module provides rate limiting functionality to prevent abuse
and ensure fair usage of API resources.

TODO: Phase 1 - Redis Backend Implementation
- Create rate_limit/backends/redis.py with RedisRateLimiter
- Use settings.REDIS_URL to auto-select backend
- Maintain same interface for seamless migration
- See atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md for details
"""

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from uuid import UUID

from pattern_stack.atoms.security.audit import auditor


class RateLimitExceededError(Exception):
    """Exception raised when rate limit is exceeded."""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: int | None = None,
    ):
        super().__init__(message)
        self.retry_after = retry_after


class RateLimiter:
    """Simple in-memory rate limiter.

    Note: This is a basic implementation suitable for single-instance applications.
    For production use with multiple instances, consider using Redis or another
    distributed cache.
    """

    def __init__(self) -> None:
        """Initialize the rate limiter."""
        # Store request counts: {key: [(timestamp, count)]}
        self._counts: dict[str, list[tuple[datetime, int]]] = defaultdict(list)

    def _clean_old_entries(self, key: str, window: timedelta) -> None:
        """Remove old entries outside the time window.

        Args:
            key: The rate limit key
            window: The time window for rate limiting
        """
        now = datetime.now(UTC)
        cutoff = now - window

        if key in self._counts:
            self._counts[key] = [
                (ts, count) for ts, count in self._counts[key] if ts > cutoff
            ]

    def check_rate_limit(
        self,
        key: str,
        limit: int,
        window: timedelta,
        cost: int = 1,
    ) -> tuple[bool, int | None]:
        """Check if rate limit is exceeded.

        Args:
            key: Unique key for rate limiting (e.g., user_id + endpoint)
            limit: Maximum number of requests allowed
            window: Time window for rate limiting
            cost: Cost of this request (default: 1)

        Returns:
            Tuple of (is_allowed, retry_after_seconds)
        """
        now = datetime.now(UTC)
        self._clean_old_entries(key, window)

        # Calculate current count
        current_count = sum(count for _, count in self._counts[key])

        if current_count + cost > limit:
            # Calculate retry after
            if self._counts[key]:
                oldest_entry = self._counts[key][0][0]
                retry_after = int((oldest_entry + window - now).total_seconds())
            else:
                retry_after = int(window.total_seconds())

            return False, max(1, retry_after)

        # Add new request
        self._counts[key].append((now, cost))
        return True, None

    def reset(self, key: str | None = None) -> None:
        """Reset rate limit counters.

        Args:
            key: Specific key to reset, or None to reset all
        """
        if key:
            self._counts.pop(key, None)
        else:
            self._counts.clear()


class RateLimitConfig:
    """Configuration for rate limiting."""

    def __init__(
        self,
        # User creation limits
        user_creation_per_hour: int = 5,
        user_creation_per_day: int = 20,
        # General API limits
        api_requests_per_minute: int = 60,
        api_requests_per_hour: int = 1000,
        # Burst limits
        burst_requests_per_second: int = 10,
    ):
        """Initialize rate limit configuration.

        Args:
            user_creation_per_hour: Max user creations per hour
            user_creation_per_day: Max user creations per day
            api_requests_per_minute: Max API requests per minute
            api_requests_per_hour: Max API requests per hour
            burst_requests_per_second: Max burst requests per second
        """
        self.user_creation_per_hour = user_creation_per_hour
        self.user_creation_per_day = user_creation_per_day
        self.api_requests_per_minute = api_requests_per_minute
        self.api_requests_per_hour = api_requests_per_hour
        self.burst_requests_per_second = burst_requests_per_second


class UserRateLimiter:
    """Rate limiter specifically for user operations."""

    def __init__(
        self,
        limiter: RateLimiter | None = None,
        config: RateLimitConfig | None = None,
    ):
        """Initialize user rate limiter.

        Args:
            limiter: RateLimiter instance (creates new if None)
            config: Rate limit configuration (uses defaults if None)
        """
        self.limiter = limiter or RateLimiter()
        self.config = config or RateLimitConfig()

    def check_user_creation(
        self,
        user_id: UUID | str | None,
        ip_address: str | None = None,
    ) -> None:
        """Check rate limit for user creation.

        Args:
            user_id: ID of the user creating the account
            ip_address: IP address of the request

        Raises:
            RateLimitExceeded: If rate limit is exceeded
        """
        # Check per-hour limit
        key_hour = f"user_creation:hour:{user_id or ip_address or 'anonymous'}"
        allowed, retry_after = self.limiter.check_rate_limit(
            key_hour,
            self.config.user_creation_per_hour,
            timedelta(hours=1),
        )

        if not allowed:
            # Log the rate limit event
            auditor.log_rate_limit(
                user_id=user_id,
                endpoint="user_creation",
                limit=self.config.user_creation_per_hour,
                window="hour",
                metadata={"ip_address": ip_address},
            )
            raise RateLimitExceededError(
                f"User creation rate limit exceeded. Try again in {retry_after} seconds.",
                retry_after=retry_after,
            )

        # Check per-day limit
        key_day = f"user_creation:day:{user_id or ip_address or 'anonymous'}"
        allowed, retry_after = self.limiter.check_rate_limit(
            key_day,
            self.config.user_creation_per_day,
            timedelta(days=1),
        )

        if not allowed:
            # Log the rate limit event
            auditor.log_rate_limit(
                user_id=user_id,
                endpoint="user_creation",
                limit=self.config.user_creation_per_day,
                window="day",
                metadata={"ip_address": ip_address},
            )
            raise RateLimitExceededError(
                f"Daily user creation limit reached. Try again in {retry_after} seconds.",
                retry_after=retry_after,
            )

    def check_api_request(
        self,
        user_id: UUID | str,
        endpoint: str,
        cost: int = 1,
    ) -> None:
        """Check rate limit for general API requests.

        Args:
            user_id: ID of the user making the request
            endpoint: The API endpoint being accessed
            cost: Cost of this request (default: 1)

        Raises:
            RateLimitExceeded: If rate limit is exceeded
        """
        # Check burst limit (per second)
        key_burst = f"api:burst:{user_id}:{endpoint}"
        allowed, retry_after = self.limiter.check_rate_limit(
            key_burst,
            self.config.burst_requests_per_second,
            timedelta(seconds=1),
            cost=cost,
        )

        if not allowed:
            auditor.log_rate_limit(
                user_id=user_id,
                endpoint=endpoint,
                limit=self.config.burst_requests_per_second,
                window="second",
            )
            raise RateLimitExceededError(
                "Too many requests. Please slow down.",
                retry_after=retry_after,
            )

        # Check per-minute limit
        key_minute = f"api:minute:{user_id}"
        allowed, retry_after = self.limiter.check_rate_limit(
            key_minute,
            self.config.api_requests_per_minute,
            timedelta(minutes=1),
            cost=cost,
        )

        if not allowed:
            auditor.log_rate_limit(
                user_id=user_id,
                endpoint=endpoint,
                limit=self.config.api_requests_per_minute,
                window="minute",
            )
            raise RateLimitExceededError(
                f"Rate limit exceeded. Try again in {retry_after} seconds.",
                retry_after=retry_after,
            )


# Global rate limiter instance
rate_limiter: UserRateLimiter = UserRateLimiter()
