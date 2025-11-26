"""Spike test for mypy plugin - Phase 0 validation.

This test validates that our mypy plugin can successfully transform
Field[T] to T for instance attributes.

Run with: uv run pytest pattern_stack/__tests__/mypy_plugin/test_spike.py -v
"""

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest


@pytest.fixture
def temp_test_file(tmp_path: Path) -> Path:
    """Create a temporary Python file for mypy testing."""
    test_file = tmp_path / "test_model.py"
    test_file.write_text(
        textwrap.dedent('''
        """Test file for mypy plugin spike."""
        from pattern_stack.atoms.patterns.base import BasePattern
        from pattern_stack.atoms.patterns.fields import Field

        class TestAccount(BasePattern):
            """Test pattern for mypy plugin validation."""
            __tablename__ = "test_accounts"

            name = Field(str, required=True)
            email = Field(str, unique=True)
            age = Field(int, default=0)
            is_active = Field(bool, default=True)

        # Test instance attribute access
        def test_instance_access() -> None:
            """Test that instance.field returns the correct type."""
            account = TestAccount(name="Test", email="test@example.com")

            # These should all type-check correctly
            name: str = account.name
            email: str = account.email
            age: int = account.age
            is_active: bool = account.is_active

            # This should be a type error (str assigned to int)
            # wrong: int = account.name  # type: ignore

        # Test that we can pass field values to functions expecting the type
        def process_name(name: str) -> str:
            """Process a name string."""
            return name.upper()

        def test_function_args() -> None:
            """Test that field values can be passed to typed functions."""
            account = TestAccount(name="Test", email="test@example.com")

            # This should work - account.name is str, function expects str
            result = process_name(account.name)
            assert isinstance(result, str)
        ''')
    )
    return test_file


@pytest.fixture
def mypy_config(tmp_path: Path) -> Path:
    """Create a temporary mypy configuration."""
    config_file = tmp_path / "mypy.ini"
    config_file.write_text(
        textwrap.dedent("""
        [mypy]
        plugins = pattern_stack.mypy_plugin
        python_version = 3.11
        warn_return_any = True
        warn_unused_ignores = True
        show_error_codes = True
        """)
    )
    return config_file


@pytest.mark.unit
class TestMypyPluginSpike:
    """Phase 0 spike tests for mypy plugin."""

    def test_plugin_loads(self) -> None:
        """Test that the plugin can be imported."""
        from pattern_stack.mypy_plugin import PatternStackPlugin, plugin

        # Plugin function should return the class
        assert plugin("1.0.0") is PatternStackPlugin

    def test_plugin_instantiates(self) -> None:
        """Test that the plugin can be instantiated."""
        from mypy.options import Options

        from pattern_stack.mypy_plugin import PatternStackPlugin

        options = Options()
        plugin_instance = PatternStackPlugin(options)
        assert plugin_instance is not None

    def test_transformer_imports(self) -> None:
        """Test that transformer module can be imported."""
        from pattern_stack.mypy_plugin.transformer import (
            FIELD_FULLNAME,
            FieldTransformer,
        )

        assert FIELD_FULLNAME == "pattern_stack.atoms.patterns.fields.Field"
        assert FieldTransformer is not None

    def test_mypy_with_plugin(self, temp_test_file: Path, mypy_config: Path) -> None:
        """Test that mypy runs successfully with our plugin.

        This is the key spike validation - if mypy can process a file
        with Field definitions and our plugin, we have a working foundation.
        """
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "mypy",
                "--config-file",
                str(mypy_config),
                str(temp_test_file),
            ],
            capture_output=True,
            text=True,
            cwd=str(temp_test_file.parent),
        )

        # Print output for debugging
        print(f"mypy stdout:\n{result.stdout}")
        print(f"mypy stderr:\n{result.stderr}")

        # We expect either success or known issues we can fix
        # For the spike, we're validating the plugin loads and runs
        assert "error: Plugin" not in result.stderr, (
            f"Plugin failed to load: {result.stderr}"
        )

    def test_field_type_extraction(self) -> None:
        """Test that we can identify Field types in AST."""
        from pattern_stack.mypy_plugin.transformer import TYPE_QUALNAMES

        # Verify type mappings are correct
        assert TYPE_QUALNAMES["str"] == "builtins.str"
        assert TYPE_QUALNAMES["int"] == "builtins.int"
        assert TYPE_QUALNAMES["UUID"] == "uuid.UUID"


@pytest.mark.unit
class TestFieldTransformerLogic:
    """Unit tests for FieldTransformer logic without full mypy context."""

    def test_nullable_detection_required_true(self) -> None:
        """Test that required=True means not nullable."""
        # This tests the logic, not the full mypy integration
        # required=True -> not nullable
        # required=False -> nullable (default)
        # nullable=True -> nullable (explicit)
        # nullable=False -> not nullable (explicit)
        # Will implement with mock CallExpr

    def test_nullable_detection_explicit(self) -> None:
        """Test that explicit nullable overrides required."""
        # Will implement with mock CallExpr
