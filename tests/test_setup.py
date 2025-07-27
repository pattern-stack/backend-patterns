import pytest


@pytest.mark.unit
def test_pytest_setup():
    """Verify pytest is configured correctly."""
    assert True


@pytest.mark.unit
async def test_async_pytest_setup():
    """Verify async pytest is configured correctly."""
    assert True


@pytest.mark.integration
async def test_database_fixture(async_session):
    """Verify database fixtures work correctly."""
    assert async_session is not None
