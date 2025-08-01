"""Tests for session management."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.data.session import create_session, get_db


@pytest.mark.unit
class TestSessionManagement:
    """Test session management functions."""

    @patch("pattern_stack.atoms.data.session._get_session_factory")
    async def test_get_db_success(self, mock_session_factory):
        """Test successful session creation and cleanup."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_factory_instance = AsyncMock()
        mock_factory_instance.__aenter__.return_value = mock_session
        mock_factory_instance.__aexit__.return_value = None
        mock_session_factory.return_value.return_value = mock_factory_instance

        async for session in get_db():
            assert session is mock_session
            # Simulate successful request

        # Verify rollback was not called (no exception)
        mock_session.rollback.assert_not_called()

    @patch("pattern_stack.atoms.data.session._get_session_factory")
    async def test_create_session(self, mock_session_factory):
        """Test standalone session creation."""
        mock_session = MagicMock(spec=AsyncSession)
        mock_session_factory.return_value.return_value = mock_session

        session = await create_session()

        assert session is mock_session
        mock_session_factory.assert_called_once()

    @patch("pattern_stack.atoms.data.session.get_engine")
    @patch("pattern_stack.atoms.data.session.async_sessionmaker")
    def test_session_factory_configuration(self, mock_sessionmaker, mock_get_engine):
        """Test that session factory is configured correctly."""
        from pattern_stack.atoms.data.session import _get_session_factory

        mock_engine = MagicMock()
        mock_get_engine.return_value = mock_engine

        _get_session_factory()

        mock_sessionmaker.assert_called_once_with(
            bind=mock_engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
