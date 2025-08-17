"""Extended tests for Pattern Stack ArchitectureValidator to improve coverage."""

import tempfile
from pathlib import Path
from unittest.mock import patch

from pattern_stack.core.validator import ArchitectureValidator


class TestValidatorExtendedCoverage:
    """Extended tests to improve validator coverage."""

    def test_validate_project_skips_directories(self) -> None:
        """Test that validate_project skips __pycache__, migrations, __tests__, .git."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create pattern_stack directory structure
            ps_dir = Path(tmpdir) / "pattern_stack"
            ps_dir.mkdir()

            # Create directories that should be skipped
            for skip_dir in ["__pycache__", "migrations", "__tests__", ".git"]:
                skip_path = ps_dir / skip_dir
                skip_path.mkdir()
                (skip_path / "test.py").write_text("import os")

            # Create one file that should be validated
            atoms_dir = ps_dir / "atoms"
            atoms_dir.mkdir()
            (atoms_dir / "valid.py").write_text("import os")

            validator = ArchitectureValidator()
            result = validator.validate_project(Path(tmpdir))

            # Should only validate the one file in atoms/
            assert result.file_count == 1
            assert len(result.files_validated) == 1
            assert "valid.py" in str(result.files_validated[0])

    def test_validate_file_structure_violations(self) -> None:
        """Test that validate_file properly adds structure violations to result."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write("import os\n")
            f.flush()

            validator = ArchitectureValidator()

            # Mock _validate_layer_structure to return violations
            with patch.object(
                validator,
                "_validate_layer_structure",
                return_value=["Structure violation 1", "Structure violation 2"],
            ):
                result = validator.validate_file(Path(f.name))

                assert not result.is_valid
                assert len(result.errors) == 2
                assert "Structure violation 1" in result.errors
                assert "Structure violation 2" in result.errors

            Path(f.name).unlink()

    def test_validate_imports_permission_error(self) -> None:
        """Test _validate_imports handles PermissionError."""
        import os

        import pytest

        # Skip this test if running as root, since root can read files regardless of permissions
        if os.geteuid() == 0:
            pytest.skip("Test cannot run as root (root bypasses file permissions)")

        validator = ArchitectureValidator()

        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write("import os\n")
            f.flush()

            # Make file unreadable
            try:
                Path(f.name).chmod(0o000)

                with patch.object(
                    validator, "_get_layer_from_path", return_value="atoms"
                ):
                    violations = validator._validate_imports(f.name)

                    assert len(violations) == 1
                    assert "Permission denied" in violations[0]
                    assert str(f.name) in violations[0]
            finally:
                # Always restore permissions, even if test fails
                Path(f.name).chmod(0o644)

            Path(f.name).unlink()

    def test_validate_imports_unicode_decode_error(self) -> None:
        """Test _validate_imports handles UnicodeDecodeError."""
        validator = ArchitectureValidator()

        with tempfile.NamedTemporaryFile(mode="wb", suffix=".py", delete=False) as f:
            # Write invalid UTF-8 bytes to trigger UnicodeDecodeError
            # These are continuation bytes (0x80-0x83) without a valid UTF-8 start byte
            # In UTF-8, continuation bytes must follow a valid start byte (0xC0-0xFF)
            # Using them alone creates an invalid sequence that cannot be decoded
            f.write(b"\x80\x81\x82\x83")
            f.flush()

            with patch.object(validator, "_get_layer_from_path", return_value="atoms"):
                violations = validator._validate_imports(f.name)

                assert len(violations) == 1
                assert "Unable to decode file" in violations[0]
                assert str(f.name) in violations[0]

            Path(f.name).unlink()

    def test_validate_imports_generic_exception(self) -> None:
        """Test _validate_imports handles generic exceptions."""
        validator = ArchitectureValidator()

        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write("import os\n")
            f.flush()

            with (
                patch.object(validator, "_get_layer_from_path", return_value="atoms"),
                patch("builtins.open", side_effect=Exception("Unexpected error")),
            ):
                violations = validator._validate_imports(f.name)

                assert len(violations) == 1
                assert "Error parsing" in violations[0]
                assert "Unexpected error" in violations[0]

            Path(f.name).unlink()

    def test_validate_naming_skips_private_files(self) -> None:
        """Test _validate_naming skips private files (starting with _)."""
        validator = ArchitectureValidator()

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", prefix="_private_", delete=False
        ) as f:
            f.write("class SomeClass:\n    pass\n")
            f.flush()

            warnings = validator._validate_naming(Path(f.name))

            # Should return empty warnings for private files
            assert warnings == []

            Path(f.name).unlink()

    def test_validate_naming_handles_os_error(self) -> None:
        """Test _validate_naming handles OSError when reading file."""
        validator = ArchitectureValidator()

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", prefix="service_", delete=False
        ) as f:
            f.write("class WrongName:\n    pass\n")
            f.flush()

            with (
                patch.object(
                    validator, "_get_layer_from_path", return_value="features"
                ),
                patch("builtins.open", side_effect=OSError("File error")),
            ):
                warnings = validator._validate_naming(Path(f.name))

                # Should return empty warnings on OSError
                assert warnings == []

            Path(f.name).unlink()

    def test_validate_naming_handles_syntax_error(self) -> None:
        """Test _validate_naming handles SyntaxError in file."""
        validator = ArchitectureValidator()

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", prefix="service_", delete=False
        ) as f:
            f.write("invalid python syntax !!!")
            f.flush()

            with patch.object(
                validator, "_get_layer_from_path", return_value="features"
            ):
                warnings = validator._validate_naming(Path(f.name))

                # Should return empty warnings on SyntaxError
                assert warnings == []

            Path(f.name).unlink()

    def test_validate_layer_structure_root_level_files(self) -> None:
        """Test _validate_layer_structure allows root-level files in pattern_stack."""
        validator = ArchitectureValidator()

        # Test file directly in pattern_stack/ (should be allowed)
        violations = validator._validate_layer_structure(
            Path("/project/pattern_stack/main.py")
        )
        assert violations == []

        # Test file in unrecognized subdirectory (should have violation)
        violations = validator._validate_layer_structure(
            Path("/project/pattern_stack/unknown_dir/file.py")
        )
        assert len(violations) == 1
        assert "not in recognized layer structure" in violations[0]

        # Test allowed subdirectories
        for allowed in ["__tests__", "testing", "core", "cli"]:
            violations = validator._validate_layer_structure(
                Path(f"/project/pattern_stack/{allowed}/file.py")
            )
            assert violations == []

    def test_validate_layer_structure_outside_pattern_stack(self) -> None:
        """Test _validate_layer_structure for files outside pattern_stack."""
        validator = ArchitectureValidator()

        # File outside pattern_stack should not generate violations
        violations = validator._validate_layer_structure(
            Path("/other/directory/file.py")
        )
        assert violations == []

    def test_validate_file_all_violation_types(self) -> None:
        """Test validate_file combines all types of violations correctly."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write("from pattern_stack.features.users.models import User\n")
            f.write("class WrongName:\n    pass\n")
            f.flush()

            validator = ArchitectureValidator()

            with (
                patch.object(validator, "_get_layer_from_path", return_value="atoms"),
                patch.object(
                    validator,
                    "_get_expected_pattern",
                    return_value=validator.NAMING_PATTERNS["service"],
                ),
            ):
                result = validator.validate_file(
                    Path(f.name), include_warnings=True, check_naming=True
                )

                # Should have import violation as error
                assert len(result.errors) > 0
                assert any(
                    "cannot import from higher layer" in e for e in result.errors
                )

                # Should have naming warning
                assert len(result.warnings) > 0
                assert any("WrongName" in w for w in result.warnings)

            Path(f.name).unlink()
