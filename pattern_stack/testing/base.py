"""Base test classes for Pattern Stack applications.

This module provides foundational test classes that implement common testing patterns
for different layers of the atomic architecture.
"""

from typing import TypeVar

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.database import Base

T = TypeVar("T", bound=Base)


class BaseServiceTest:
    """Base class for service layer tests with common patterns.
    
    This class provides utilities for testing business logic and service layers
    in Pattern Stack applications. It includes database assertion helpers and
    common fixtures.
    
    Example:
        class TestUserService(BaseServiceTest):
            async def test_create_user(self, db_session):
                user = await user_service.create_user(...)
                await self.assert_db_object_exists(
                    db_session, User, email=user.email
                )
    """

    @pytest.fixture
    def db_session(self, async_session: AsyncSession) -> AsyncSession:
        """Provide database session to test methods."""
        return async_session

    async def assert_db_object_exists(
        self, session: AsyncSession, model_class: type[T], **filters
    ) -> T:
        """Assert that an object exists in the database and return it.
        
        Args:
            session: Database session
            model_class: The SQLAlchemy model class to query
            **filters: Field filters to apply to the query
            
        Returns:
            The found database object
            
        Raises:
            AssertionError: If the object is not found
        """
        from sqlalchemy import select

        stmt = select(model_class).filter_by(**filters)
        result = await session.execute(stmt)
        obj = result.scalar_one_or_none()

        assert obj is not None, (
            f"{model_class.__name__} not found with filters: {filters}"
        )
        return obj

    async def assert_db_object_not_exists(
        self, session: AsyncSession, model_class: type[T], **filters
    ) -> None:
        """Assert that an object does not exist in the database.
        
        Args:
            session: Database session
            model_class: The SQLAlchemy model class to query
            **filters: Field filters to apply to the query
            
        Raises:
            AssertionError: If the object is found when it shouldn't exist
        """
        from sqlalchemy import select

        stmt = select(model_class).filter_by(**filters)
        result = await session.execute(stmt)
        obj = result.scalar_one_or_none()

        assert obj is None, (
            f"{model_class.__name__} unexpectedly found with filters: {filters}"
        )


class BaseAPITest:
    """Base class for API endpoint tests with common patterns.
    
    This class provides utilities for testing HTTP endpoints in Pattern Stack
    applications. It includes helper methods for validation, authentication,
    and common API testing patterns.
    
    Example:
        class TestUserAPI(BaseAPITest):
            def test_create_user_validation(self, client, auth_headers):
                response = client.post("/users", json={}, headers=auth_headers)
                assert response.status_code == 422
                self.assert_validation_error(response.json(), "email")
    """

    @pytest.fixture
    def api_headers(self) -> dict[str, str]:
        """Provide common API headers."""
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    @pytest.fixture
    def auth_headers(self, api_headers: dict[str, str]) -> dict[str, str]:
        """Provide authenticated API headers."""
        # This will be extended when auth is implemented
        return {
            **api_headers,
            "Authorization": "Bearer test-token",
        }

    def assert_validation_error(self, response_json: dict, field: str) -> None:
        """Assert that a validation error exists for a specific field.
        
        Args:
            response_json: The JSON response from a failed validation
            field: The field name that should have a validation error
            
        Raises:
            AssertionError: If no validation error is found for the field
        """
        assert response_json.get("detail")
        errors = response_json["detail"]

        if isinstance(errors, list):
            field_errors = [e for e in errors if e.get("loc", [""])[0] == field]
            assert field_errors, f"No validation error found for field: {field}"
        else:
            assert field in str(errors), (
                f"Field '{field}' not mentioned in error: {errors}"
            )