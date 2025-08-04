"""Tests for Pattern Stack architecture validation CLI."""

import sys
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from _pytest.capture import CaptureFixture
from _pytest.monkeypatch import MonkeyPatch

from pattern_stack.organisms.cli.validate import main, validate_architecture


class TestValidateArchitecture:
    """Test suite for validate_architecture function."""

    def test_validate_architecture_no_violations(self, tmp_path: Path) -> None:
        """Test validation with no architecture violations."""
        # Create a valid pattern_stack structure
        pattern_stack_dir = tmp_path / "pattern_stack"
        pattern_stack_dir.mkdir()

        # Create a valid atoms file
        atoms_dir = pattern_stack_dir / "atoms"
        atoms_dir.mkdir()
        atoms_file = atoms_dir / "database.py"
        atoms_file.write_text("""
\"\"\"Valid atoms layer file.\"\"\"
import os
from typing import Optional
""")

        # Create a valid features file
        features_dir = pattern_stack_dir / "features"
        features_dir.mkdir()
        features_file = features_dir / "users.py"
        features_file.write_text("""
\"\"\"Valid features layer file.\"\"\"
from pattern_stack.atoms.database import Base
""")

        violations, file_count = validate_architecture(tmp_path)

        assert violations == []
        assert file_count == 2

    def test_validate_architecture_with_violations(self, tmp_path: Path) -> None:
        """Test validation with architecture violations."""
        # Create a pattern_stack structure with violations
        pattern_stack_dir = tmp_path / "pattern_stack"
        pattern_stack_dir.mkdir()

        # Create an atoms file that violates architecture (imports from features)
        atoms_dir = pattern_stack_dir / "atoms"
        atoms_dir.mkdir()
        atoms_file = atoms_dir / "database.py"
        atoms_file.write_text("""
\"\"\"Invalid atoms layer file.\"\"\"
from pattern_stack.features.users import User  # Violation!
""")

        violations, file_count = validate_architecture(tmp_path)

        assert len(violations) > 0
        assert file_count == 1
        # Check that the violation message contains the file path
        assert any("database.py" in str(v) for v in violations)

    def test_validate_architecture_pattern_stack_not_found(
        self, tmp_path: Path
    ) -> None:
        """Test validation when pattern_stack directory doesn't exist."""
        violations, file_count = validate_architecture(tmp_path)

        assert violations == []
        assert file_count == 0

    def test_validate_architecture_skips_pycache_and_migrations(
        self, tmp_path: Path
    ) -> None:
        """Test that validation skips __pycache__ and migrations directories."""
        pattern_stack_dir = tmp_path / "pattern_stack"
        pattern_stack_dir.mkdir()

        # Create __pycache__ directory with Python file
        pycache_dir = pattern_stack_dir / "__pycache__"
        pycache_dir.mkdir()
        pycache_file = pycache_dir / "test.py"
        pycache_file.write_text("# Should be skipped")

        # Create migrations directory with Python file
        migrations_dir = pattern_stack_dir / "migrations"
        migrations_dir.mkdir()
        migrations_file = migrations_dir / "001_initial.py"
        migrations_file.write_text("# Should be skipped")

        # Create a regular file that should be checked
        regular_file = pattern_stack_dir / "models.py"
        regular_file.write_text("# Should be checked")

        _, file_count = validate_architecture(tmp_path)

        assert file_count == 1  # Only regular_file should be counted

    def test_validate_architecture_multiple_violations_in_file(
        self, tmp_path: Path
    ) -> None:
        """Test validation with multiple violations in a single file."""
        pattern_stack_dir = tmp_path / "pattern_stack"
        pattern_stack_dir.mkdir()

        # Create an atoms file with multiple violations
        atoms_dir = pattern_stack_dir / "atoms"
        atoms_dir.mkdir()
        atoms_file = atoms_dir / "database.py"
        atoms_file.write_text("""
\"\"\"Invalid atoms layer file with multiple violations.\"\"\"
from pattern_stack.features.users import User
from pattern_stack.molecules.auth import AuthService
from pattern_stack.organisms.api import APIRouter
""")

        with patch(
            "pattern_stack.organisms.cli.validate.AtomicArchitectureValidator.validate_imports"
        ) as mock_validate:
            # Mock multiple violations
            mock_validate.return_value = [
                "atoms cannot import from features",
                "atoms cannot import from molecules",
                "atoms cannot import from organisms",
            ]

            violations, _ = validate_architecture(tmp_path)

            assert len(violations) == 4  # File path + 3 violations
            assert violations[0].endswith("database.py:")
            assert all(v.startswith("  - ") for v in violations[1:])


class TestMain:
    """Test suite for the main CLI function."""

    def test_main_no_violations(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test main function with no violations."""
        # Create a valid pattern_stack structure
        pattern_stack_dir = tmp_path / "pattern_stack"
        pattern_stack_dir.mkdir()
        valid_file = pattern_stack_dir / "models.py"
        valid_file.write_text("# Valid file")

        # Mock command line arguments
        test_args = ["validate.py", "--root", str(tmp_path)]
        monkeypatch.setattr(sys, "argv", test_args)

        # Test that it exits with 0 when no violations
        with pytest.raises(SystemExit) as exc_info:
            main()

        assert exc_info.value.code == 0

    def test_main_with_violations(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Test main function with violations."""
        # Create pattern_stack with violations
        pattern_stack_dir = tmp_path / "pattern_stack"
        pattern_stack_dir.mkdir()

        # Mock validate_architecture to return violations
        with patch(
            "pattern_stack.organisms.cli.validate.validate_architecture"
        ) as mock_validate:
            mock_validate.return_value = (
                ["\nfile.py:", "  - violation 1", "  - violation 2"],
                1,
            )

            # Mock command line arguments
            test_args = ["validate.py", "--root", str(tmp_path)]
            monkeypatch.setattr(sys, "argv", test_args)

            # Test that it exits with 1 when violations found
            with pytest.raises(SystemExit) as exc_info:
                main()

            assert exc_info.value.code == 1

            # Check output
            captured = capsys.readouterr()
            assert "ARCHITECTURE VIOLATIONS FOUND" in captured.out
            assert "violation 1" in captured.out
            assert "Total violations: 2" in captured.out

    def test_main_verbose_mode(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Test main function in verbose mode."""
        # Create a valid pattern_stack structure
        pattern_stack_dir = tmp_path / "pattern_stack"
        pattern_stack_dir.mkdir()

        # Mock validate_architecture
        with patch(
            "pattern_stack.organisms.cli.validate.validate_architecture"
        ) as mock_validate:
            mock_validate.return_value = ([], 5)  # No violations, 5 files checked

            # Mock command line arguments with verbose flag
            test_args = ["validate.py", "--root", str(tmp_path), "--verbose"]
            monkeypatch.setattr(sys, "argv", test_args)

            with pytest.raises(SystemExit) as exc_info:
                main()

            assert exc_info.value.code == 0

            # Check verbose output
            captured = capsys.readouterr()
            assert "Checked 5 Python files" in captured.out

    def test_main_help_message(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Test that help message is displayed correctly."""
        # Mock command line arguments with help flag
        test_args = ["validate.py", "--help"]
        monkeypatch.setattr(sys, "argv", test_args)

        with pytest.raises(SystemExit):
            main()

        captured = capsys.readouterr()
        assert "Validate Pattern Stack architecture boundaries" in captured.out
        assert "Architecture Rules:" in captured.out
        assert "--verbose" in captured.out

    def test_main_pattern_stack_not_found(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Test main function when pattern_stack directory doesn't exist."""
        # Use a temp directory without pattern_stack
        test_args = ["validate.py", "--root", str(tmp_path)]
        monkeypatch.setattr(sys, "argv", test_args)

        with pytest.raises(SystemExit) as exc_info:
            main()

        assert exc_info.value.code == 0  # No violations when directory not found

        captured = capsys.readouterr()
        assert "pattern_stack directory not found" in captured.out


class TestIntegration:
    """Integration tests for the CLI."""

    def test_cli_integration_with_real_validator(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test CLI integration with the real AtomicArchitectureValidator."""
        # Create a pattern_stack structure with a real violation
        pattern_stack_dir = tmp_path / "pattern_stack"
        atoms_dir = pattern_stack_dir / "atoms"
        atoms_dir.mkdir(parents=True)

        # Create an atoms file that imports from features (violation)
        atoms_file = atoms_dir / "test.py"
        atoms_file.write_text("""
from pattern_stack.features.users import User
""")

        test_args = ["validate.py", "--root", str(tmp_path)]
        monkeypatch.setattr(sys, "argv", test_args)

        with pytest.raises(SystemExit) as exc_info:
            main()

        # Should exit with 1 due to violation
        assert exc_info.value.code == 1

    def test_cli_default_root_directory(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test CLI with default root directory (current working directory)."""
        with patch("pattern_stack.organisms.cli.validate.Path.cwd") as mock_cwd:
            mock_cwd.return_value = Path("/fake/path")

            with patch(
                "pattern_stack.organisms.cli.validate.validate_architecture"
            ) as mock_validate:
                mock_validate.return_value = ([], 0)

                test_args = ["validate.py"]  # No --root argument
                monkeypatch.setattr(sys, "argv", test_args)

                with pytest.raises(SystemExit):
                    main()

                # Should use current working directory
                mock_validate.assert_called_once_with(Path("/fake/path"))
