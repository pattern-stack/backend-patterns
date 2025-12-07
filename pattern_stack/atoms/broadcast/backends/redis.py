"""Redis pub/sub broadcast backend.

This backend uses Redis pub/sub for broadcasting events to subscribers.
Suitable for multi-instance deployments where events need to be distributed
across processes.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
from typing import TYPE_CHECKING, Any

from pattern_stack.atoms.broadcast.base import (
    BroadcastBackend,
    BroadcastHandler,
)
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from redis.asyncio import Redis
    from redis.asyncio.client import PubSub

logger = get_logger(__name__)


class RedisBroadcastBackend(BroadcastBackend):
    """Redis pub/sub based broadcast backend."""

    def __init__(
        self,
        redis_url: str,
        channel_prefix: str = "sync",
    ) -> None:
        """Initialize Redis broadcast backend.

        Args:
            redis_url: Redis connection URL
            channel_prefix: Prefix for all channel names (default: "sync")
        """
        self._redis_url = redis_url
        self._channel_prefix = channel_prefix
        self._redis: Redis | None = None
        self._pubsub: PubSub | None = None
        self._subscriptions: dict[str, BroadcastHandler] = {}
        self._listener_task: asyncio.Task[None] | None = None

    def _make_channel_name(self, channel: str) -> str:
        """Create prefixed channel name.

        Args:
            channel: Base channel name

        Returns:
            Prefixed channel name (e.g., "sync:order")
        """
        return f"{self._channel_prefix}:{channel}"

    def _extract_channel(self, full_channel: str) -> str | None:
        """Extract base channel name from prefixed name.

        Args:
            full_channel: Full channel name with prefix

        Returns:
            Base channel name or None if prefix doesn't match
        """
        prefix = f"{self._channel_prefix}:"
        if full_channel.startswith(prefix):
            return full_channel[len(prefix) :]
        return None

    async def _ensure_connected(self) -> Redis:
        """Ensure Redis connection is established.

        Returns:
            Connected Redis client
        """
        if self._redis is None:
            from redis.asyncio import Redis

            self._redis = Redis.from_url(
                self._redis_url,
                decode_responses=True,
            )
            logger.info("Redis broadcast backend connected")
        return self._redis

    async def broadcast(
        self,
        channel: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        """Broadcast event via Redis pub/sub.

        Args:
            channel: Channel name to broadcast to
            event_type: Type of event being broadcast
            payload: Event data
        """
        redis = await self._ensure_connected()

        message = json.dumps(
            {
                "type": event_type,
                "payload": payload,
            }
        )

        channel_name = self._make_channel_name(channel)
        await redis.publish(channel_name, message)

        logger.debug(f"Broadcasted {event_type} to channel {channel_name}")

    async def subscribe(
        self,
        channel: str,
        handler: BroadcastHandler,
    ) -> None:
        """Subscribe to channel via Redis pub/sub.

        Args:
            channel: Channel name to subscribe to
            handler: Async function to call on events
        """
        redis = await self._ensure_connected()

        if self._pubsub is None:
            self._pubsub = redis.pubsub()

        channel_name = self._make_channel_name(channel)
        await self._pubsub.subscribe(channel_name)
        self._subscriptions[channel] = handler

        # Start listener task if not running
        if self._listener_task is None:
            self._listener_task = asyncio.create_task(self._listen())
        elif self._listener_task.done():
            # Check if the previous task failed and log it
            try:
                self._listener_task.result()
            except Exception as e:
                logger.warning(f"Previous listener task failed, restarting: {e}")
            self._listener_task = asyncio.create_task(self._listen())

        logger.info(f"Subscribed to channel {channel_name}")

    async def _listen(self) -> None:
        """Listen for messages from Redis pub/sub."""
        if self._pubsub is None:
            return

        try:
            async for message in self._pubsub.listen():
                if message["type"] != "message":
                    continue

                # Extract channel name
                channel_full = message["channel"]
                if isinstance(channel_full, bytes):
                    channel_full = channel_full.decode("utf-8")

                channel = self._extract_channel(channel_full)
                if channel is None:
                    continue

                # Get handler for this channel
                handler = self._subscriptions.get(channel)
                if handler is None:
                    continue

                # Parse and dispatch message
                try:
                    data_str = message["data"]
                    if isinstance(data_str, bytes):
                        data_str = data_str.decode("utf-8")

                    data = json.loads(data_str)
                    event_type = data["type"]
                    payload = data["payload"]

                    await handler(event_type, payload)

                except Exception as e:
                    logger.error(f"Error processing message on {channel}: {e}")

        except asyncio.CancelledError:
            logger.debug("Redis listener task cancelled")
        except Exception as e:
            logger.error(f"Error in Redis listener: {e}")

    async def unsubscribe(self, channel: str) -> None:
        """Unsubscribe from channel.

        Args:
            channel: Channel name to unsubscribe from
        """
        if self._pubsub is None:
            return

        channel_name = self._make_channel_name(channel)
        await self._pubsub.unsubscribe(channel_name)
        self._subscriptions.pop(channel, None)

        logger.info(f"Unsubscribed from channel {channel_name}")

    @property
    def supports_push(self) -> bool:
        """Redis pub/sub supports server push."""
        return True

    async def health_check(self) -> bool:
        """Check Redis connectivity.

        Returns:
            True if Redis is accessible, False otherwise
        """
        try:
            redis = await self._ensure_connected()
            ping_result = redis.ping()
            # Handle both sync and async ping responses
            if hasattr(ping_result, "__await__"):
                result = await ping_result
            else:
                result = ping_result
            return bool(result)
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            return False

    async def close(self) -> None:
        """Close Redis connections."""
        if self._listener_task:
            self._listener_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._listener_task
            self._listener_task = None

        if self._pubsub:
            await self._pubsub.close()
            self._pubsub = None

        if self._redis:
            await self._redis.close()
            self._redis = None

        self._subscriptions.clear()

        logger.info("Redis broadcast backend closed")
