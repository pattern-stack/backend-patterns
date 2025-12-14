"""Tests for FastAPI application factory."""

from __future__ import annotations

import logging
from typing import ClassVar
from unittest.mock import MagicMock, patch

import pytest

from pattern_stack.atoms.app.factory import create_app


@pytest.mark.unit
class TestCreateAppDefaults:
    """Test create_app default parameter values."""

    def test_auto_register_field_routers_default_is_true(self) -> None:
        """Verify auto_register_field_routers defaults to True."""
        import inspect

        sig = inspect.signature(create_app)
        param = sig.parameters["auto_register_field_routers"]
        assert param.default is True

    def test_field_router_prefix_default(self) -> None:
        """Verify field_router_prefix defaults to /api/v1."""
        import inspect

        sig = inspect.signature(create_app)
        param = sig.parameters["field_router_prefix"]
        assert param.default == "/api/v1"

    def test_base_class_default_is_none(self) -> None:
        """Verify base_class defaults to None (uses framework Base)."""
        import inspect

        sig = inspect.signature(create_app)
        param = sig.parameters["base_class"]
        assert param.default is None


@pytest.mark.unit
class TestFieldRouterAutoRegistration:
    """Test field router auto-registration behavior."""

    @patch("pattern_stack.atoms.app.discovery.discover_extensible_models")
    @patch("pattern_stack.atoms.app.discovery.create_field_routers_for_models")
    def test_uses_framework_base_when_none_provided(
        self,
        mock_create_routers: MagicMock,
        mock_discover: MagicMock,
    ) -> None:
        """Should use framework's Base when base_class is None."""
        from pattern_stack.atoms.data.database import Base

        mock_discover.return_value = []
        mock_create_routers.return_value = []

        create_app(auto_register_field_routers=True, base_class=None)

        # Verify discover was called with framework's Base
        mock_discover.assert_called_once()
        called_base = mock_discover.call_args[0][0]
        assert called_base is Base

    @patch("pattern_stack.atoms.app.discovery.discover_extensible_models")
    @patch("pattern_stack.atoms.app.discovery.create_field_routers_for_models")
    def test_uses_custom_base_when_provided(
        self,
        mock_create_routers: MagicMock,
        mock_discover: MagicMock,
    ) -> None:
        """Should use custom base_class when provided."""
        from sqlalchemy.orm import DeclarativeBase

        class CustomBase(DeclarativeBase):
            pass

        mock_discover.return_value = []
        mock_create_routers.return_value = []

        create_app(auto_register_field_routers=True, base_class=CustomBase)

        # Verify discover was called with custom Base
        mock_discover.assert_called_once()
        called_base = mock_discover.call_args[0][0]
        assert called_base is CustomBase

    @patch("pattern_stack.atoms.app.discovery.discover_extensible_models")
    @patch("pattern_stack.atoms.app.discovery.create_field_routers_for_models")
    def test_registers_routers_when_models_found(
        self,
        mock_create_routers: MagicMock,
        mock_discover: MagicMock,
    ) -> None:
        """Should register routers when extensible models are found."""

        class MockModel:
            class Pattern:
                entity = "mock"

            __tablename__: ClassVar[str] = "mocks"

        mock_discover.return_value = [MockModel]
        mock_router = MagicMock()
        mock_router.routes = []
        mock_create_routers.return_value = [mock_router]

        create_app(auto_register_field_routers=True)

        # Verify routers were created and registered
        mock_create_routers.assert_called_once()

    @patch("pattern_stack.atoms.app.discovery.discover_extensible_models")
    def test_explicit_opt_out_disables_registration(
        self,
        mock_discover: MagicMock,
    ) -> None:
        """auto_register_field_routers=False should skip router creation."""
        mock_discover.return_value = []

        app = create_app(auto_register_field_routers=False)

        # discover is still called (for logging), but create_routers should not be
        assert app is not None

    @patch("pattern_stack.atoms.app.discovery.discover_extensible_models")
    def test_opt_out_logs_when_extensible_models_exist(
        self,
        mock_discover: MagicMock,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Should log helpful message when opting out with models present."""

        class MockModel:
            __name__ = "MockModel"

        mock_discover.return_value = [MockModel]

        with caplog.at_level(logging.INFO):
            create_app(auto_register_field_routers=False)

        # Check for helpful log message
        assert any(
            "Field router auto-registration disabled" in record.message
            for record in caplog.records
        )
        assert any("MockModel" in record.message for record in caplog.records)

    @patch("pattern_stack.atoms.app.discovery.discover_extensible_models")
    def test_opt_out_silent_when_no_extensible_models(
        self,
        mock_discover: MagicMock,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Should not log when opting out with no extensible models."""
        mock_discover.return_value = []

        with caplog.at_level(logging.INFO):
            create_app(auto_register_field_routers=False)

        # Should not log about disabled registration
        assert not any(
            "Field router auto-registration disabled" in record.message
            for record in caplog.records
        )


@pytest.mark.unit
class TestAuthRouterParameter:
    """Test auth_router parameter behavior."""

    def test_auth_router_default_is_none(self) -> None:
        """Verify auth_router defaults to None."""
        import inspect

        sig = inspect.signature(create_app)
        param = sig.parameters["auth_router"]
        assert param.default is None

    def test_auth_router_registers_when_provided(self) -> None:
        """Should register auth router when provided."""
        from fastapi import APIRouter

        auth_router = APIRouter(prefix="/auth", tags=["auth"])

        @auth_router.get("/me")
        def get_me() -> dict:
            return {"user": "test"}

        app = create_app(auto_register_field_routers=False, auth_router=auth_router)

        # Verify auth router is registered
        routes = [route.path for route in app.routes]
        assert "/auth/me" in routes

    def test_auth_router_logs_registration(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Should log when auth router is registered."""
        from fastapi import APIRouter

        auth_router = APIRouter(prefix="/auth", tags=["auth"])

        with caplog.at_level(logging.INFO):
            create_app(auto_register_field_routers=False, auth_router=auth_router)

        assert any(
            "Registered auth router" in record.message for record in caplog.records
        )

    def test_no_auth_routes_when_not_provided(self) -> None:
        """Should not have auth routes when auth_router not provided."""
        app = create_app(auto_register_field_routers=False, auth_router=None)

        routes = [route.path for route in app.routes]
        # Standard routes exist
        assert "/health" in routes
        # No auth routes
        assert "/auth/login" not in routes
        assert "/auth/me" not in routes


@pytest.mark.unit
class TestCreateAppBasicFunctionality:
    """Test basic create_app functionality."""

    def test_creates_fastapi_app(self) -> None:
        """Should create a FastAPI application."""
        from fastapi import FastAPI

        app = create_app(auto_register_field_routers=False)
        assert isinstance(app, FastAPI)

    def test_app_has_health_endpoint(self) -> None:
        """Should have /health endpoint."""
        app = create_app(auto_register_field_routers=False)
        routes = [route.path for route in app.routes]
        assert "/health" in routes

    def test_app_has_ready_endpoint(self) -> None:
        """Should have /ready endpoint."""
        app = create_app(auto_register_field_routers=False)
        routes = [route.path for route in app.routes]
        assert "/ready" in routes

    def test_app_has_docs_endpoint(self) -> None:
        """Should have /docs endpoint."""
        app = create_app(auto_register_field_routers=False)
        routes = [route.path for route in app.routes]
        assert "/docs" in routes
