"""Tests for Pattern Stack ArchitectureValidator."""

import tempfile
import textwrap
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pattern_stack.core.types import LayerType, ValidationResult
from pattern_stack.core.validator import ArchitectureValidator, assert_follows_atomic_architecture


class TestArchitectureValidator:
    """Test ArchitectureValidator class."""

    def test_init(self) -> None:
        """Test ArchitectureValidator initialization."""
        validator = ArchitectureValidator()
        assert hasattr(validator, "_cache")
        assert validator._cache == {}

    def test_validate_project_no_pattern_stack_dir(self) -> None:
        """Test validate_project when pattern_stack directory doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            validator = ArchitectureValidator()
            result = validator.validate_project(Path(tmpdir))
            
            assert not result.is_valid
            assert len(result.errors) == 1
            assert "pattern_stack directory not found" in result.errors[0]

    def test_validate_project_with_files(self) -> None:
        """Test validate_project with Python files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create pattern_stack directory structure
            ps_dir = Path(tmpdir) / "pattern_stack"
            atoms_dir = ps_dir / "atoms"
            atoms_dir.mkdir(parents=True)
            
            # Create a valid Python file
            (atoms_dir / "test.py").write_text(
                'from pattern_stack.atoms.shared import settings\n'
            )
            
            # Create __pycache__ that should be skipped
            cache_dir = atoms_dir / "__pycache__"
            cache_dir.mkdir()
            (cache_dir / "test.pyc").write_text("bytecode")
            
            validator = ArchitectureValidator()
            result = validator.validate_project(Path(tmpdir))
            
            assert result.file_count == 1  # Only test.py, not .pyc
            assert result.validation_time > 0

    def test_validate_file_basic(self) -> None:
        """Test validate_file basic functionality."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write('"""Test file."""\nimport os\n')
            f.flush()
            
            validator = ArchitectureValidator()
            result = validator.validate_file(Path(f.name))
            
            assert result.file_count == 1
            assert Path(f.name) in result.files_validated
            
            Path(f.name).unlink()

    def test_validate_file_with_violations(self) -> None:
        """Test validate_file detects violations."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Create atoms file importing from features (violation)
            f.write('from pattern_stack.features.users.models import User\n')
            f.flush()
            
            validator = ArchitectureValidator()
            
            # Mock the layer detection
            with patch.object(validator, "_get_layer_from_path", return_value="atoms"):
                result = validator.validate_file(Path(f.name))
                
                assert not result.is_valid
                assert len(result.errors) > 0
            
            Path(f.name).unlink()

    def test_validate_file_with_naming_warnings(self) -> None:
        """Test validate_file generates naming warnings."""
        with tempfile.NamedTemporaryFile(
            mode="w", 
            suffix=".py", 
            dir=tempfile.gettempdir(),
            prefix="service_",
            delete=False
        ) as f:
            # Create a service file with wrong naming
            f.write('class WrongName:\n    pass\n')
            f.flush()
            
            validator = ArchitectureValidator()
            
            # Mock layer detection
            with patch.object(validator, "_get_layer_from_path", return_value="features"):
                with patch.object(validator, "_get_expected_pattern") as mock_pattern:
                    mock_pattern.return_value = validator.NAMING_PATTERNS["service"]
                    
                    result = validator.validate_file(
                        Path(f.name),
                        include_warnings=True,
                        check_naming=True
                    )
                    
                    assert len(result.warnings) > 0
            
            Path(f.name).unlink()

    def test_validate_imports_no_layer(self) -> None:
        """Test _validate_imports when file has no layer."""
        validator = ArchitectureValidator()
        
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write("import os\n")
            f.flush()
            
            violations = validator._validate_imports(Path(f.name))
            assert violations == []
            
            Path(f.name).unlink()

    def test_validate_imports_layer_hierarchy_violation(self) -> None:
        """Test _validate_imports detects layer hierarchy violations."""
        validator = ArchitectureValidator()
        
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Atoms importing from features
            f.write('from pattern_stack.features.users.models import User\n')
            f.flush()
            
            with patch.object(validator, "_get_layer_from_path", return_value="atoms"):
                violations = validator._validate_imports(f.name)
                
                assert len(violations) == 1
                assert "atoms" in violations[0]
                assert "features" in violations[0]
            
            Path(f.name).unlink()

    def test_validate_imports_cross_feature_violation(self) -> None:
        """Test _validate_imports detects cross-feature imports."""
        validator = ArchitectureValidator()
        
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            # Feature importing from another feature
            f.write('from pattern_stack.features.auth.models import Auth\n')
            f.flush()
            
            with patch.object(validator, "_get_layer_from_path", return_value="features"):
                with patch.object(validator, "_is_same_feature", return_value=False):
                    violations = validator._validate_imports(f.name)
                    
                    assert len(violations) == 1
                    assert "Cross-feature import" in violations[0]
            
            Path(f.name).unlink()

    def test_validate_imports_file_errors(self) -> None:
        """Test _validate_imports handles file errors."""
        validator = ArchitectureValidator()
        
        # File not found
        violations = validator._validate_imports("/nonexistent/atoms/file.py")
        assert len(violations) == 1
        assert "File not found" in violations[0]
        assert "/nonexistent/atoms/file.py" in violations[0]
        
        # Syntax error
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write("invalid python syntax !!!")
            f.flush()
            
            with patch.object(validator, "_get_layer_from_path", return_value="atoms"):
                violations = validator._validate_imports(f.name)
                assert len(violations) == 1
                assert "Syntax error" in violations[0]
            
            Path(f.name).unlink()

    def test_validate_naming(self) -> None:
        """Test _validate_naming method."""
        validator = ArchitectureValidator()
        
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            prefix="service_",
            delete=False
        ) as f:
            f.write(textwrap.dedent('''
                class UserService:
                    """Correct naming."""
                    pass
                
                class WrongName:
                    """Wrong naming."""
                    pass
            '''))
            f.flush()
            
            with patch.object(validator, "_get_layer_from_path", return_value="features"):
                with patch.object(validator, "_get_expected_pattern") as mock_pattern:
                    mock_pattern.return_value = validator.NAMING_PATTERNS["service"]
                    
                    warnings = validator._validate_naming(Path(f.name))
                    
                    # Should have warning for WrongName but not UserService
                    assert len(warnings) == 1
                    assert "WrongName" in warnings[0]
                    assert "UserService" not in warnings[0]
            
            Path(f.name).unlink()

    def test_validate_layer_structure(self) -> None:
        """Test _validate_layer_structure method."""
        validator = ArchitectureValidator()
        
        # Test file in unrecognized location
        violations = validator._validate_layer_structure(
            Path("/tmp/pattern_stack/unknown/file.py")
        )
        assert len(violations) == 1
        assert "not in recognized layer structure" in violations[0]
        
        # Test file in recognized layer
        violations = validator._validate_layer_structure(
            Path("/tmp/pattern_stack/atoms/file.py")
        )
        assert violations == []
        
        # Test file in allowed non-layer directory
        violations = validator._validate_layer_structure(
            Path("/tmp/pattern_stack/testing/file.py")
        )
        assert violations == []

    def test_get_layer_from_path(self) -> None:
        """Test _get_layer_from_path method."""
        validator = ArchitectureValidator()
        
        assert validator._get_layer_from_path("app/atoms/data/base.py") == "atoms"
        assert validator._get_layer_from_path("app/features/users/models.py") == "features"
        assert validator._get_layer_from_path("app/molecules/auth/service.py") == "molecules"
        assert validator._get_layer_from_path("app/organisms/api/v1/users.py") == "organisms"
        assert validator._get_layer_from_path("app/utils/helpers.py") is None

    def test_get_layer_from_module(self) -> None:
        """Test _get_layer_from_module method."""
        validator = ArchitectureValidator()
        
        assert validator._get_layer_from_module("pattern_stack.atoms.data") == "atoms"
        assert validator._get_layer_from_module("pattern_stack.features.users") == "features"
        assert validator._get_layer_from_module("pattern_stack.molecules.auth") == "molecules"
        assert validator._get_layer_from_module("pattern_stack.organisms.api") == "organisms"
        assert validator._get_layer_from_module("pattern_stack.utils") is None

    def test_is_same_feature(self) -> None:
        """Test _is_same_feature method."""
        validator = ArchitectureValidator()
        
        # Same feature
        assert validator._is_same_feature(
            "app/features/users/models.py",
            "pattern_stack.features.users.schemas"
        )
        
        # Different features
        assert not validator._is_same_feature(
            "app/features/users/models.py",
            "pattern_stack.features.auth.models"
        )
        
        # File not in features
        assert not validator._is_same_feature(
            "app/atoms/data/base.py",
            "pattern_stack.features.users.models"
        )
        
        # Module not in features
        assert not validator._is_same_feature(
            "app/features/users/models.py",
            "pattern_stack.atoms.data"
        )

    def test_get_module_name(self) -> None:
        """Test _get_module_name method."""
        validator = ArchitectureValidator()
        
        # Test with ast.Import
        import ast
        import_node = ast.Import(names=[ast.alias(name="os", asname=None)])
        assert validator._get_module_name(import_node) == "os"
        
        # Test with ast.ImportFrom
        from_node = ast.ImportFrom(module="pattern_stack.atoms", names=[])
        assert validator._get_module_name(from_node) == "pattern_stack.atoms"
        
        # Test with None module
        from_node_none = ast.ImportFrom(module=None, names=[])
        assert validator._get_module_name(from_node_none) is None

    def test_get_expected_pattern(self) -> None:
        """Test _get_expected_pattern method."""
        validator = ArchitectureValidator()
        
        # Features layer patterns
        pattern = validator._get_expected_pattern("features", "service", "TestService")
        assert pattern == validator.NAMING_PATTERNS["service"]
        
        pattern = validator._get_expected_pattern("features", "models", "User")
        assert pattern == validator.NAMING_PATTERNS["model"]
        
        pattern = validator._get_expected_pattern("features", "user_schema", "UserSchema")
        assert pattern == validator.NAMING_PATTERNS["schema"]
        
        # Molecules layer patterns
        pattern = validator._get_expected_pattern("molecules", "user_api", "UserAPI")
        assert pattern == validator.NAMING_PATTERNS["api"]
        
        pattern = validator._get_expected_pattern("molecules", "trade_workflow", "TradeWorkflow")
        assert pattern == validator.NAMING_PATTERNS["workflow"]
        
        # No pattern
        pattern = validator._get_expected_pattern("atoms", "data", "Database")
        assert pattern is None


class TestAssertFollowsAtomicArchitecture:
    """Test assert_follows_atomic_architecture function."""

    def test_valid_file(self) -> None:
        """Test assertion passes for valid file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write('"""Valid file."""\nimport os\n')
            f.flush()
            
            # Mock the validator to return no violations
            with patch("pattern_stack.testing.architecture.validator.AtomicArchitectureValidator") as mock_class:
                mock_class.validate_imports.return_value = []
                
                # Should not raise
                assert_follows_atomic_architecture(f.name)
            
            Path(f.name).unlink()

    def test_invalid_file(self) -> None:
        """Test assertion fails for invalid file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write('from pattern_stack.features.users.models import User\n')
            f.flush()
            
            # Mock the validator to return violations
            with patch("pattern_stack.testing.architecture.validator.AtomicArchitectureValidator") as mock_class:
                mock_class.validate_imports.return_value = [
                    "Layer 'atoms' cannot import from 'features'"
                ]
                
                with pytest.raises(AssertionError) as exc_info:
                    assert_follows_atomic_architecture(f.name)
                
                assert "Atomic architecture violations found" in str(exc_info.value)
                assert "atoms" in str(exc_info.value)
                assert "features" in str(exc_info.value)
            
            Path(f.name).unlink()

    def test_with_path_object(self) -> None:
        """Test assertion works with Path object."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write('import os\n')
            f.flush()
            
            with patch("pattern_stack.testing.architecture.validator.AtomicArchitectureValidator") as mock_class:
                mock_class.validate_imports.return_value = []
                
                # Should work with Path object
                assert_follows_atomic_architecture(Path(f.name))
            
            Path(f.name).unlink()


class TestLayerType:
    """Test LayerType integration with validator."""

    def test_can_import_from_validation(self) -> None:
        """Test LayerType.can_import_from works correctly in validator."""
        # Test that atoms can't import from features
        assert not LayerType.ATOMS.can_import_from(LayerType.FEATURES)
        
        # Test that features can import from atoms
        assert LayerType.FEATURES.can_import_from(LayerType.ATOMS)
        
        # Test that organisms can import from all layers
        for layer in LayerType:
            assert LayerType.ORGANISMS.can_import_from(layer)