"""Tests for Pattern Stack base test classes."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import Column, Integer, String

from pattern_stack.atoms.database import Base
from pattern_stack.testing.base import BaseServiceTest, BaseAPITest


# Test model for database tests
class TestUser(Base):
    """Test model for BaseServiceTest testing."""
    __tablename__ = "test_users"
    
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    name = Column(String(255), nullable=False)


class TestBaseServiceTest:
    """Test suite for BaseServiceTest class."""

    def test_db_session_fixture_provides_async_session(self):
        """Test that db_session fixture properly provides AsyncSession."""
        # Create a mock async session
        mock_session = AsyncMock(spec=AsyncSession)
        
        # Create instance of BaseServiceTest
        test_instance = BaseServiceTest()
        
        # Call the fixture method directly
        result = test_instance.db_session(mock_session)
        
        # Verify it returns the same session
        assert result is mock_session

    @pytest.mark.asyncio
    async def test_assert_db_object_exists_success(self):
        """Test assert_db_object_exists when object exists."""
        # Create mock session and result
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_user = TestUser(id=1, email="test@example.com", name="Test User")
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result
        
        # Create test instance
        test_instance = BaseServiceTest()
        
        # Call method
        result = await test_instance.assert_db_object_exists(
            mock_session, TestUser, email="test@example.com"
        )
        
        # Verify result
        assert result is mock_user
        mock_session.execute.assert_called_once()
        
        # Verify the SQL statement was properly constructed
        call_args = mock_session.execute.call_args[0][0]
        assert hasattr(call_args, 'compile')  # It's a SQLAlchemy statement

    @pytest.mark.asyncio
    async def test_assert_db_object_exists_failure(self):
        """Test assert_db_object_exists when object doesn't exist."""
        # Create mock session and result
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result
        
        # Create test instance
        test_instance = BaseServiceTest()
        
        # Call method and expect AssertionError
        with pytest.raises(AssertionError) as exc_info:
            await test_instance.assert_db_object_exists(
                mock_session, TestUser, email="nonexistent@example.com"
            )
        
        # Verify error message
        assert "TestUser not found with filters" in str(exc_info.value)
        assert "email" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_assert_db_object_not_exists_success(self):
        """Test assert_db_object_not_exists when object doesn't exist."""
        # Create mock session and result
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result
        
        # Create test instance
        test_instance = BaseServiceTest()
        
        # Call method - should not raise
        await test_instance.assert_db_object_not_exists(
            mock_session, TestUser, email="nonexistent@example.com"
        )
        
        # Verify session was called
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_assert_db_object_not_exists_failure(self):
        """Test assert_db_object_not_exists when object exists."""
        # Create mock session and result
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_user = TestUser(id=1, email="test@example.com", name="Test User")
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result
        
        # Create test instance
        test_instance = BaseServiceTest()
        
        # Call method and expect AssertionError
        with pytest.raises(AssertionError) as exc_info:
            await test_instance.assert_db_object_not_exists(
                mock_session, TestUser, email="test@example.com"
            )
        
        # Verify error message
        assert "TestUser unexpectedly found with filters" in str(exc_info.value)
        assert "email" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_assert_db_object_exists_with_multiple_filters(self):
        """Test assert_db_object_exists with multiple filter criteria."""
        # Create mock session and result
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_user = TestUser(id=1, email="test@example.com", name="Test User")
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result
        
        # Create test instance
        test_instance = BaseServiceTest()
        
        # Call method with multiple filters
        result = await test_instance.assert_db_object_exists(
            mock_session, TestUser, email="test@example.com", name="Test User"
        )
        
        # Verify result
        assert result is mock_user
        mock_session.execute.assert_called_once()