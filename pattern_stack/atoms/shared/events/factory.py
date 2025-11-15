"""Factory for creating and managing event store instances.

This module provides the factory pattern for selecting and configuring
the appropriate event storage backend based on application settings.
"""

from typing import Any

from pattern_stack.atoms.shared.events.store import EventStore
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)

# Global event store instance
_event_store: EventStore | None = None


def get_event_store() -> EventStore:
    """Get the configured event store instance (singleton).

    This function returns the appropriate event store backend based on
    the EVENT_BACKEND setting. It uses a singleton pattern to ensure
    only one instance exists per backend configuration.

    Returns:
        The configured EventStore instance

    Raises:
        ValueError: If the configured backend is unknown
        RuntimeError: If backend initialization fails
    """
    global _event_store

    if _event_store is None:
        from pattern_stack.atoms.config.settings import get_settings

        settings = get_settings()

        # Get backend configuration
        backend = getattr(settings, "EVENT_BACKEND", "database")

        logger.info(f"Initializing event store with backend: {backend}")

        if backend == "database":
            # Create async session factory that wraps get_db
            from contextlib import asynccontextmanager

            from pattern_stack.atoms.data.session import get_db
            from pattern_stack.atoms.shared.events.backends.database import (
                DatabaseEventStore,
            )

            def session_factory() -> Any:
                """Create an async database session context manager."""

                @asynccontextmanager
                async def _wrapper() -> Any:
                    async for session in get_db():
                        yield session
                        break

                return _wrapper()

            _event_store = DatabaseEventStore(
                session_factory=session_factory,
                publish_to_bus=getattr(settings, "EVENT_PUBLISH_TO_BUS", True),
            )

        elif backend == "memory":
            from pattern_stack.atoms.shared.events.backends.memory import (
                MemoryEventStore,
            )

            _event_store = MemoryEventStore(
                max_events=getattr(settings, "EVENT_MEMORY_MAX_EVENTS", 10000)
            )

        elif backend == "redis":
            # Future implementation
            raise NotImplementedError(
                "Redis backend is not yet implemented. "
                "Please use 'database' or 'memory' backend."
            )

        else:
            raise ValueError(
                f"Unknown event backend: {backend}. "
                f"Valid options are: 'database', 'memory'"
            )

        logger.info(f"Event store initialized with {backend} backend")

    return _event_store


def reset_event_store() -> None:
    """Reset the event store instance.

    This function clears the singleton instance, forcing a new one
    to be created on the next call to get_event_store(). This is
    primarily useful for testing.
    """
    global _event_store

    if _event_store is not None:
        logger.debug("Resetting event store instance")
        _event_store = None


async def cleanup_expired_events() -> int:
    """Cleanup expired events using the configured backend.

    This is a convenience function that can be called periodically
    (e.g., from a cron job or background task) to clean up expired events.

    Returns:
        Number of events cleaned up
    """
    store = get_event_store()
    return await store.cleanup()


async def get_event_store_health() -> dict[str, Any]:
    """Get health status of the event store.

    Returns:
        Dictionary with health information
    """
    store = get_event_store()
    return await store.health_check()


# Factory configuration for different environments
class EventStoreConfig:
    """Configuration for event store factory.

    This class can be used to configure the event store factory
    for different environments without modifying settings.
    """

    @staticmethod
    async def validate() -> bool:
        """Validate event store configuration and connectivity.

        This method performs startup health checks to ensure the event
        system is properly configured and can connect to its backend.

        Returns:
            True if validation passes

        Raises:
            ValueError: If backend configuration is invalid
            NotImplementedError: If backend is not yet implemented
            RuntimeError: If backend connectivity fails
        """
        from pattern_stack.atoms.config.settings import get_settings

        settings = get_settings()
        backend = getattr(settings, "EVENT_BACKEND", "database")

        logger.info(f"Validating event store configuration for backend: {backend}")

        if backend == "memory":
            # Memory backend is always available
            logger.info("Memory backend validated successfully")
            return True

        elif backend == "database":
            # Validate database configuration
            try:
                from pattern_stack.atoms.data.session import get_db

                # Test that we can create a database session
                async for _session in get_db():
                    # If we can get a session, configuration is valid
                    logger.info("Database backend validated successfully")
                    return True
                # If loop completes without yielding, database is not configured
                raise RuntimeError("Database session generator did not yield any sessions")
            except Exception as e:
                error_msg = (
                    f"Database backend validation failed: {e}. "
                    f"Please check DATABASE_URL setting and database connectivity."
                )
                logger.error(error_msg)
                raise RuntimeError(error_msg) from e

        elif backend == "redis":
            # Future implementation
            raise NotImplementedError(
                "Redis backend is not yet implemented. "
                "Please use 'database' or 'memory' backend."
            )

        else:
            raise ValueError(
                f"Unknown event backend: {backend}. "
                f"Valid options are: 'database', 'memory'"
            )

    @staticmethod
    def configure_for_testing(publish_to_bus: bool = True) -> None:
        """Configure event store for testing with memory backend.

        Args:
            publish_to_bus: Whether to publish events to EventBus (default: True)
        """
        global _event_store

        # Reset any existing store
        reset_event_store()

        # Force memory backend
        from pattern_stack.atoms.shared.events.backends.memory import MemoryEventStore

        _event_store = MemoryEventStore(max_events=1000, publish_to_bus=publish_to_bus)
        logger.debug("Event store configured for testing with memory backend")

    @staticmethod
    def configure_for_production(
        database_url: str | None = None, publish_to_bus: bool = True
    ) -> None:
        """Configure event store for production with database backend.

        Args:
            database_url: Optional database URL override
            publish_to_bus: Whether to publish events to EventBus
        """
        global _event_store

        # Reset any existing store
        reset_event_store()

        from pattern_stack.atoms.data.session import get_session_manager
        from pattern_stack.atoms.shared.events.backends.database import (
            DatabaseEventStore,
        )

        # Use provided URL or fall back to settings
        if database_url:
            session_manager = get_session_manager(database_url)
        else:
            from pattern_stack.atoms.config.settings import get_settings

            settings = get_settings()
            session_manager = get_session_manager(settings.DATABASE_URL)

        # Create session factory from manager
        def session_factory() -> Any:
            """Create an async database session context manager."""
            return session_manager.get_session()

        _event_store = DatabaseEventStore(
            session_factory=session_factory, publish_to_bus=publish_to_bus
        )

        logger.debug("Event store configured for production with database backend")
