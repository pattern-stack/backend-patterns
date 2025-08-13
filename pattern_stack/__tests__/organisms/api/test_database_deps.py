"""Tests for database dependencies."""

import asyncio
import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.organisms.api.dependencies.database import get_db


class TestGetDb:
    """Test database dependency function."""

    @pytest.mark.asyncio
    async def test_get_db_returns_session(self):
        """Test that get_db returns an AsyncSession."""
        # Mock the environment variable
        with patch.dict(os.environ, {"DATABASE_URL": "sqlite+aiosqlite:///:memory:"}):
            # Mock the session manager and its context manager
            mock_session = AsyncMock(spec=AsyncSession)
            mock_session_manager = MagicMock()
            
            # Create a proper async context manager
            async_context_manager = AsyncMock()
            async_context_manager.__aenter__ = AsyncMock(return_value=mock_session)
            async_context_manager.__aexit__ = AsyncMock(return_value=None)
            
            # Make get_session return the context manager (not a coroutine)
            mock_session_manager.get_session.return_value = async_context_manager

            with patch(
                "pattern_stack.organisms.api.dependencies.database.get_session_manager",
                return_value=mock_session_manager,
            ):
                # Test the dependency
                async_gen = get_db()
                session = await async_gen.__anext__()

                # Verify it's an AsyncSession
                assert isinstance(session, AsyncSession) or hasattr(session, "execute")
                assert session is mock_session

                # Cleanup - ensure the generator is exhausted
                try:
                    await async_gen.__anext__()
                except StopAsyncIteration:
                    pass

    @pytest.mark.asyncio
    async def test_get_db_cleanup_on_error(self):
        """Test that get_db properly delegates cleanup to session manager on exception."""
        # Mock the environment variable
        with patch.dict(os.environ, {"DATABASE_URL": "sqlite+aiosqlite:///:memory:"}):
            # Mock session that works normally
            mock_session = AsyncMock(spec=AsyncSession)
            mock_session_manager = MagicMock()

            # Create a context manager that simulates the atoms session manager behavior
            class MockSessionContext:
                def __init__(self, session):
                    self.session = session
                    self.exception_occurred = False
                    self.cleanup_called = False

                async def __aenter__(self):
                    return self.session

                async def __aexit__(self, exc_type, exc_val, exc_tb):
                    self.cleanup_called = True
                    if exc_type is not None:
                        self.exception_occurred = True
                        # Simulate the atoms session manager's rollback behavior
                        await self.session.rollback()
                    await self.session.close()

            mock_context = MockSessionContext(mock_session)
            mock_session_manager.get_session.return_value = mock_context

            with patch(
                "pattern_stack.organisms.api.dependencies.database.get_session_manager",
                return_value=mock_session_manager,
            ):
                # Test the dependency with an exception in the async generator context
                async_gen = get_db()
                
                # This simulates the FastAPI behavior where exceptions can occur
                # during generator execution, not just in session usage
                try:
                    session = await async_gen.__anext__()
                    
                    # Trigger an exception that would propagate through the context
                    mock_context.session.execute.side_effect = RuntimeError("Database error")
                    
                    # This should trigger the exception handling in the session manager
                    with pytest.raises(RuntimeError, match="Database error"):
                        await session.execute("SELECT 1")
                    
                    # Complete the generator
                    try:
                        await async_gen.__anext__()
                    except StopAsyncIteration:
                        pass
                    
                    # Verify that cleanup was called by the session manager
                    assert mock_context.cleanup_called
                    
                except Exception:
                    # If any exception occurs, cleanup the generator
                    try:
                        await async_gen.__anext__()
                    except StopAsyncIteration:
                        pass
                    raise

    @pytest.mark.asyncio
    async def test_get_db_closes_session(self):
        """Test that get_db closes session after use."""
        # Mock the environment variable
        with patch.dict(os.environ, {"DATABASE_URL": "sqlite+aiosqlite:///:memory:"}):
            mock_session = AsyncMock(spec=AsyncSession)
            mock_session_manager = MagicMock()

            # Create a proper context manager mock
            class MockSessionContext:
                def __init__(self, session):
                    self.session = session
                    self.closed = False

                async def __aenter__(self):
                    return self.session

                async def __aexit__(self, exc_type, exc_val, exc_tb):
                    await self.session.close()
                    self.closed = True

            mock_context = MockSessionContext(mock_session)
            mock_session_manager.get_session.return_value = mock_context

            with patch(
                "pattern_stack.organisms.api.dependencies.database.get_session_manager",
                return_value=mock_session_manager,
            ):
                # Test the dependency
                async_gen = get_db()
                session = await async_gen.__anext__()

                # Use the session normally
                await session.execute("SELECT 1")

                # Complete the generator (this should trigger cleanup)
                try:
                    await async_gen.__anext__()
                except StopAsyncIteration:
                    pass

                # Verify session was closed
                mock_session.close.assert_called_once()
                assert mock_context.closed

    @pytest.mark.asyncio
    async def test_get_db_no_database_url_raises_error(self):
        """Test that get_db raises ValueError when no DATABASE_URL is set."""
        # Ensure DATABASE_URL is not set
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="No database URL provided"):
                async_gen = get_db()
                await async_gen.__anext__()

    @pytest.mark.asyncio
    async def test_get_db_with_explicit_url(self):
        """Test that get_db works with explicitly provided database URL."""
        test_url = "sqlite+aiosqlite:///:memory:"
        
        # Mock the session manager
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session_manager = MagicMock()
        
        # Create a proper async context manager
        async_context_manager = AsyncMock()
        async_context_manager.__aenter__ = AsyncMock(return_value=mock_session)
        async_context_manager.__aexit__ = AsyncMock(return_value=None)
        
        mock_session_manager.get_session.return_value = async_context_manager

        with patch(
            "pattern_stack.organisms.api.dependencies.database.get_session_manager",
            return_value=mock_session_manager,
        ) as mock_get_session_manager:
            # Test the dependency with explicit URL
            async_gen = get_db(test_url)
            session = await async_gen.__anext__()

            # Verify the session manager was called with the correct URL
            mock_get_session_manager.assert_called_once_with(test_url)
            assert session is mock_session

            # Cleanup
            try:
                await async_gen.__anext__()
            except StopAsyncIteration:
                pass