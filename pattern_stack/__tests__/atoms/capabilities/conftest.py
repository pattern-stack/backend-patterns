"""Fixtures for capabilities tests."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

# Import database fixtures to make them available in this test module
from pattern_stack.testing.fixtures.database import (  # noqa: F401
    async_engine,
    database_url,
    db,
    postgres_container,
)


@pytest.fixture
def async_session(db: AsyncSession) -> AsyncSession:  # noqa: F811
    """Alias db fixture as async_session for test compatibility."""
    return db


@pytest.fixture(autouse=True)
def configure_event_store_for_tests(request, database_url: str) -> None:  # noqa: F811
    """Configure event store for integration tests.

    This fixture runs automatically for all tests in this module.
    It configures the event store with the test database URL.
    """
    from pattern_stack.atoms.shared.events.factory import (
        EventStoreConfig,
        reset_event_store,
    )

    # Reset any existing store
    reset_event_store()

    # Check if this is an integration test that needs database
    markers = [m.name for m in request.node.iter_markers()]
    if "integration" in markers or "postgres" in markers:
        # Configure with database for integration tests
        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=False
        )
    else:
        # Configure with memory for unit tests
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

    yield

    # Cleanup
    reset_event_store()
