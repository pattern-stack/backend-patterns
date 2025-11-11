"""Fixtures for molecules/apis tests."""

import pytest


@pytest.fixture
def stub_public_user():  # type: ignore[no-untyped-def]
    """Create a stub public user for testing."""

    class StubPublicUser:
        """Stub user with no special permissions."""

        id = None
        is_superuser = False

    return StubPublicUser()


@pytest.fixture
def stub_admin_user():  # type: ignore[no-untyped-def]
    """Create a stub admin user for testing."""

    class StubAdminUser:
        """Stub admin user."""

        id = None
        is_superuser = True

    return StubAdminUser()
