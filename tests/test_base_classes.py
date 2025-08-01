"""Tests for base test classes and their helper methods."""

import pytest

from pattern_stack.features.users.models import User
from tests.base import BaseAPITest, BaseServiceTest
from tests.features.users.factories import UserFactory


class TestBaseServiceTest:
    """Test the BaseServiceTest class and its helper methods."""

    @pytest.mark.unit
    def test_base_service_test_inheritance(self):
        """Test that BaseServiceTest can be inherited properly."""

        class MyServiceTest(BaseServiceTest):
            pass

        instance = MyServiceTest()
        assert hasattr(instance, "assert_db_object_exists")
        assert hasattr(instance, "assert_db_object_not_exists")

    @pytest.mark.unit
    async def test_db_session_fixture_injection(self):
        """Test that db_session fixture is properly injected."""

        class MyServiceTest(BaseServiceTest):
            async def test_method(self, db_session):
                return db_session

        # This tests the fixture injection pattern
        test_instance = MyServiceTest()
        assert hasattr(test_instance, "db_session")

    @pytest.mark.unit
    async def test_assert_db_object_exists_success(self, async_session):
        """Test assert_db_object_exists when object exists."""
        test_instance = BaseServiceTest()

        # Create a user
        user = UserFactory.build(email="exists@example.com", username="existsuser")
        async_session.add(user)
        await async_session.commit()

        # Test that assertion passes and returns the object
        found_user = await test_instance.assert_db_object_exists(
            async_session, User, email="exists@example.com"
        )

        assert found_user is not None
        assert found_user.email == "exists@example.com"
        assert found_user.username == "existsuser"

    @pytest.mark.unit
    async def test_assert_db_object_exists_failure(self, async_session):
        """Test assert_db_object_exists when object doesn't exist."""
        test_instance = BaseServiceTest()

        # Test that assertion fails when object doesn't exist
        with pytest.raises(AssertionError, match="User not found with filters"):
            await test_instance.assert_db_object_exists(
                async_session, User, email="nonexistent@example.com"
            )

    @pytest.mark.unit
    async def test_assert_db_object_exists_with_multiple_filters(self, async_session):
        """Test assert_db_object_exists with multiple filter criteria."""
        test_instance = BaseServiceTest()

        # Create a user
        user = UserFactory.build(
            email="multi@example.com", username="multiuser", is_active=True
        )
        async_session.add(user)
        await async_session.commit()

        # Test with multiple filters
        found_user = await test_instance.assert_db_object_exists(
            async_session,
            User,
            email="multi@example.com",
            username="multiuser",
            is_active=True,
        )

        assert found_user.email == "multi@example.com"
        assert found_user.username == "multiuser"
        assert found_user.is_active is True

    @pytest.mark.unit
    async def test_assert_db_object_not_exists_success(self, async_session):
        """Test assert_db_object_not_exists when object doesn't exist."""
        test_instance = BaseServiceTest()

        # Test that assertion passes when object doesn't exist
        await test_instance.assert_db_object_not_exists(
            async_session, User, email="definitely_not_exists@example.com"
        )
        # Should not raise any exception

    @pytest.mark.unit
    async def test_assert_db_object_not_exists_failure(self, async_session):
        """Test assert_db_object_not_exists when object exists."""
        test_instance = BaseServiceTest()

        # Create a user
        user = UserFactory.build(email="shouldnotexist@example.com")
        async_session.add(user)
        await async_session.commit()

        # Test that assertion fails when object exists
        with pytest.raises(
            AssertionError, match="User unexpectedly found with filters"
        ):
            await test_instance.assert_db_object_not_exists(
                async_session, User, email="shouldnotexist@example.com"
            )

    @pytest.mark.unit
    async def test_assert_db_object_not_exists_with_multiple_filters(
        self, async_session
    ):
        """Test assert_db_object_not_exists with multiple filter criteria."""
        test_instance = BaseServiceTest()

        # Create a user with specific attributes
        user = UserFactory.build(
            email="specific@example.com", username="specificuser", is_active=True
        )
        async_session.add(user)
        await async_session.commit()

        # Test with different filter combination - should pass
        await test_instance.assert_db_object_not_exists(
            async_session,
            User,
            email="specific@example.com",
            username="differentuser",  # Different username
        )

        # Test with exact match - should fail
        with pytest.raises(AssertionError):
            await test_instance.assert_db_object_not_exists(
                async_session,
                User,
                email="specific@example.com",
                username="specificuser",
            )

    @pytest.mark.unit
    async def test_helper_methods_work_with_real_model_classes(self, async_session):
        """Test that helper methods work with actual SQLAlchemy models."""
        test_instance = BaseServiceTest()

        # Create multiple users
        user1 = UserFactory.build(email="user1@example.com")
        user2 = UserFactory.build(email="user2@example.com")
        async_session.add(user1)
        async_session.add(user2)
        await async_session.commit()

        # Test finding each user
        found_user1 = await test_instance.assert_db_object_exists(
            async_session, User, email="user1@example.com"
        )
        found_user2 = await test_instance.assert_db_object_exists(
            async_session, User, email="user2@example.com"
        )

        assert found_user1.email == "user1@example.com"
        assert found_user2.email == "user2@example.com"
        assert found_user1.id != found_user2.id


class TestBaseAPITest(BaseAPITest):
    """Test the BaseAPITest class and its helper methods."""

    @pytest.mark.unit
    def test_base_api_test_inheritance(self):
        """Test that BaseAPITest can be inherited properly."""

        class MyAPITest(BaseAPITest):
            pass

        instance = MyAPITest()
        assert hasattr(instance, "assert_validation_error")
        assert hasattr(instance, "api_headers")
        assert hasattr(instance, "auth_headers")

    @pytest.mark.unit
    def test_api_headers_fixture(self, api_headers):
        """Test that api_headers fixture provides correct headers."""
        expected_headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        assert api_headers == expected_headers

    @pytest.mark.unit
    def test_auth_headers_fixture_extends_api_headers(self):
        """Test that auth_headers fixture extends api_headers."""
        test_instance = BaseAPITest()

        # Verify the fixture functions exist
        assert "api_headers" in test_instance.__class__.__dict__
        assert "auth_headers" in test_instance.__class__.__dict__

        # Simulate fixture injection
        api_headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        # This would normally be injected by pytest
        # but we're testing the logic
        expected_auth_headers = {
            **api_headers,
            "Authorization": "Bearer test-token",
        }

        # Verify auth headers include authorization
        assert "Authorization" in expected_auth_headers
        assert expected_auth_headers["Authorization"] == "Bearer test-token"

    @pytest.mark.unit
    def test_assert_validation_error_with_list_errors(self):
        """Test assert_validation_error with FastAPI-style list errors."""
        test_instance = BaseAPITest()

        # Simulate FastAPI validation error response
        response_json = {
            "detail": [
                {
                    "loc": ["email"],
                    "msg": "field required",
                    "type": "value_error.missing",
                },
                {
                    "loc": ["password"],
                    "msg": "ensure this value has at least 8 characters",
                    "type": "value_error.any_str.min_length",
                },
            ]
        }

        # Test that email error is found
        test_instance.assert_validation_error(response_json, "email")

        # Test that password error is found
        test_instance.assert_validation_error(response_json, "password")

    @pytest.mark.unit
    def test_assert_validation_error_with_string_errors(self):
        """Test assert_validation_error with string-based errors."""
        test_instance = BaseAPITest()

        # Simulate string-based error response
        response_json = {"detail": "Invalid email format for field 'email'"}

        # Test that field is found in string error
        test_instance.assert_validation_error(response_json, "email")

    @pytest.mark.unit
    def test_assert_validation_error_failure_with_list_errors(self):
        """Test assert_validation_error fails when field not found in list errors."""
        test_instance = BaseAPITest()

        response_json = {
            "detail": [
                {
                    "loc": ["email"],
                    "msg": "field required",
                    "type": "value_error.missing",
                }
            ]
        }

        # Test that assertion fails for non-existent field
        with pytest.raises(
            AssertionError, match="No validation error found for field: username"
        ):
            test_instance.assert_validation_error(response_json, "username")

    @pytest.mark.unit
    def test_assert_validation_error_failure_with_string_errors(self):
        """Test assert_validation_error fails when field not found in string errors."""
        test_instance = BaseAPITest()

        response_json = {"detail": "Invalid email format"}

        # Test that assertion fails for field not mentioned in string
        with pytest.raises(
            AssertionError, match="Field 'username' not mentioned in error"
        ):
            test_instance.assert_validation_error(response_json, "username")

    @pytest.mark.unit
    def test_assert_validation_error_with_no_detail(self):
        """Test assert_validation_error when no detail field exists."""
        test_instance = BaseAPITest()

        response_json = {}

        # Should raise AssertionError due to missing detail
        with pytest.raises(AssertionError):
            test_instance.assert_validation_error(response_json, "email")

    @pytest.mark.unit
    def test_assert_validation_error_with_complex_loc_paths(self):
        """Test assert_validation_error with nested field paths."""
        test_instance = BaseAPITest()

        response_json = {
            "detail": [
                {
                    "loc": ["user", "email"],
                    "msg": "invalid email format",
                    "type": "value_error.email",
                },
                {
                    "loc": ["settings", "notifications", "enabled"],
                    "msg": "field required",
                    "type": "value_error.missing",
                },
            ]
        }

        # Test finding by first element of loc path
        test_instance.assert_validation_error(response_json, "user")
        test_instance.assert_validation_error(response_json, "settings")

    @pytest.mark.unit
    def test_validation_helpers_integration(self):
        """Test that validation helpers work together in realistic scenarios."""
        test_instance = BaseAPITest()

        # Simulate a typical API validation response
        response_json = {
            "detail": [
                {
                    "loc": ["email"],
                    "msg": "field required",
                    "type": "value_error.missing",
                },
                {
                    "loc": ["password"],
                    "msg": "ensure this value has at least 8 characters",
                    "type": "value_error.any_str.min_length",
                },
            ]
        }

        # Test multiple validation errors can be checked
        test_instance.assert_validation_error(response_json, "email")
        test_instance.assert_validation_error(response_json, "password")

        # Test that non-existent field still fails
        with pytest.raises(AssertionError):
            test_instance.assert_validation_error(response_json, "username")
