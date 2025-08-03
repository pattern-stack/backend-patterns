"""Tests for Pattern Stack core types."""

from pathlib import Path

import pytest

from pattern_stack.core.types import (
    ComponentMetadata,
    DomainConfig,
    LayerType,
    ValidationResult,
)


class TestLayerType:
    """Test LayerType enumeration."""

    def test_layer_type_values(self) -> None:
        """Test LayerType has correct values."""
        assert LayerType.ATOMS.value == "atoms"
        assert LayerType.FEATURES.value == "features"
        assert LayerType.MOLECULES.value == "molecules"
        assert LayerType.ORGANISMS.value == "organisms"

    def test_get_hierarchy(self) -> None:
        """Test get_hierarchy returns correct order."""
        hierarchy = LayerType.get_hierarchy()
        assert hierarchy == [
            LayerType.ATOMS,
            LayerType.FEATURES,
            LayerType.MOLECULES,
            LayerType.ORGANISMS,
        ]

    def test_can_import_from(self) -> None:
        """Test can_import_from logic."""
        # Atoms can only import from atoms
        assert LayerType.ATOMS.can_import_from(LayerType.ATOMS)
        assert not LayerType.ATOMS.can_import_from(LayerType.FEATURES)
        assert not LayerType.ATOMS.can_import_from(LayerType.MOLECULES)
        assert not LayerType.ATOMS.can_import_from(LayerType.ORGANISMS)

        # Features can import from atoms and features
        assert LayerType.FEATURES.can_import_from(LayerType.ATOMS)
        assert LayerType.FEATURES.can_import_from(LayerType.FEATURES)
        assert not LayerType.FEATURES.can_import_from(LayerType.MOLECULES)
        assert not LayerType.FEATURES.can_import_from(LayerType.ORGANISMS)

        # Molecules can import from atoms, features, and molecules
        assert LayerType.MOLECULES.can_import_from(LayerType.ATOMS)
        assert LayerType.MOLECULES.can_import_from(LayerType.FEATURES)
        assert LayerType.MOLECULES.can_import_from(LayerType.MOLECULES)
        assert not LayerType.MOLECULES.can_import_from(LayerType.ORGANISMS)

        # Organisms can import from all layers
        assert LayerType.ORGANISMS.can_import_from(LayerType.ATOMS)
        assert LayerType.ORGANISMS.can_import_from(LayerType.FEATURES)
        assert LayerType.ORGANISMS.can_import_from(LayerType.MOLECULES)
        assert LayerType.ORGANISMS.can_import_from(LayerType.ORGANISMS)


class TestComponentMetadata:
    """Test ComponentMetadata dataclass."""

    def test_create_component_metadata(self) -> None:
        """Test creating ComponentMetadata."""
        metadata = ComponentMetadata(
            name="test_component",
            layer=LayerType.ATOMS,
            module_path="pattern_stack.atoms.test",
            file_path=Path("/path/to/file.py"),
            version="1.0.0",
            description="Test component",
            dependencies=["dep1", "dep2"],
            author="Test Author",
            exports=["export1", "export2"],
        )

        assert metadata.name == "test_component"
        assert metadata.layer == LayerType.ATOMS
        assert metadata.module_path == "pattern_stack.atoms.test"
        assert metadata.file_path == Path("/path/to/file.py")
        assert metadata.version == "1.0.0"
        assert metadata.description == "Test component"
        assert metadata.dependencies == ["dep1", "dep2"]
        assert metadata.author == "Test Author"
        assert metadata.exports == ["export1", "export2"]

    def test_create_component_metadata_defaults(self) -> None:
        """Test ComponentMetadata with default values."""
        metadata = ComponentMetadata(
            name="test",
            layer=LayerType.FEATURES,
            module_path="test.module",
            file_path=Path("test.py"),
        )

        assert metadata.version == "0.1.0"
        assert metadata.description == ""
        assert metadata.dependencies == []
        assert metadata.author == ""
        assert metadata.exports == []

    def test_component_metadata_post_init_validation(self) -> None:
        """Test ComponentMetadata validation in __post_init__."""
        # Test empty name validation
        with pytest.raises(ValueError, match="Component name cannot be empty"):
            ComponentMetadata(
                name="",
                layer=LayerType.ATOMS,
                module_path="test",
                file_path=Path("test.py"),
            )

        # Test layer conversion from string
        metadata = ComponentMetadata(
            name="test",
            layer="atoms",
            module_path="test",
            file_path=Path("test.py"),
        )
        assert isinstance(metadata.layer, LayerType)
        assert metadata.layer == LayerType.ATOMS

        # Test file_path conversion from string
        metadata = ComponentMetadata(
            name="test",
            layer=LayerType.ATOMS,
            module_path="test",
            file_path="test.py",
        )
        assert isinstance(metadata.file_path, Path)
        assert metadata.file_path == Path("test.py")


class TestDomainConfig:
    """Test DomainConfig dataclass."""

    def test_create_domain_config(self) -> None:
        """Test creating DomainConfig."""
        config = DomainConfig(
            name="test-domain",
            version="1.0.0",
            description="Test domain",
            author="Test Author",
            dependencies=["dep1", "dep2"],
            atoms={"atom1": {"config": "value"}},
            features={"feature1": {"enabled": True}},
            molecules={"molecule1": {}},
            organisms={"organism1": {}},
            config={"key": "value"},
        )

        assert config.name == "test-domain"
        assert config.version == "1.0.0"
        assert config.description == "Test domain"
        assert config.author == "Test Author"
        assert config.dependencies == ["dep1", "dep2"]
        assert config.atoms == {"atom1": {"config": "value"}}
        assert config.features == {"feature1": {"enabled": True}}
        assert config.molecules == {"molecule1": {}}
        assert config.organisms == {"organism1": {}}
        assert config.config == {"key": "value"}

    def test_create_domain_config_defaults(self) -> None:
        """Test DomainConfig with default values."""
        config = DomainConfig(name="test", version="1.0.0")

        assert config.description == ""
        assert config.author == ""
        assert config.dependencies == []
        assert config.atoms == {}
        assert config.features == {}
        assert config.molecules == {}
        assert config.organisms == {}
        assert config.config == {}

    def test_domain_config_post_init_validation(self) -> None:
        """Test DomainConfig validation in __post_init__."""
        # Test empty name
        with pytest.raises(ValueError, match="Domain name cannot be empty"):
            DomainConfig(name="", version="1.0.0")

        # Test empty version
        with pytest.raises(ValueError, match="Domain version cannot be empty"):
            DomainConfig(name="test", version="")

        # Test invalid domain name
        with pytest.raises(ValueError, match="Invalid domain name"):
            DomainConfig(name="test@domain", version="1.0.0")

        # Test valid domain names with hyphens and underscores
        config = DomainConfig(name="test-domain", version="1.0.0")
        assert config.name == "test-domain"

        config = DomainConfig(name="test_domain", version="1.0.0")
        assert config.name == "test_domain"


class TestValidationResult:
    """Test ValidationResult dataclass."""

    def test_create_validation_result(self) -> None:
        """Test creating ValidationResult."""
        result = ValidationResult(
            is_valid=True,
            errors=["error1", "error2"],
            warnings=["warning1"],
            file_count=10,
            files_validated=[Path("file1.py"), Path("file2.py")],
            validation_time=1.5,
        )

        assert result.is_valid
        assert result.errors == ["error1", "error2"]
        assert result.warnings == ["warning1"]
        assert result.file_count == 10
        assert result.files_validated == [Path("file1.py"), Path("file2.py")]
        assert result.validation_time == 1.5

    def test_create_validation_result_defaults(self) -> None:
        """Test ValidationResult with default values."""
        result = ValidationResult(is_valid=True)

        assert result.errors == []
        assert result.warnings == []
        assert result.file_count == 0
        assert result.files_validated == []
        assert result.validation_time == 0.0

    def test_add_error(self) -> None:
        """Test adding errors to ValidationResult."""
        result = ValidationResult(is_valid=True)
        assert result.is_valid
        assert result.errors == []

        result.add_error("Test error")
        # Check that is_valid was set to False
        is_now_invalid = result.is_valid is False
        assert is_now_invalid
        # Check errors were added
        assert len(result.errors) == 1
        assert result.errors[0] == "Test error"

        result.add_error("Another error")
        assert len(result.errors) == 2
        assert result.errors == ["Test error", "Another error"]

    def test_add_warning(self) -> None:
        """Test adding warnings to ValidationResult."""
        result = ValidationResult(is_valid=True)
        assert result.warnings == []

        result.add_warning("Test warning")
        assert result.is_valid  # Warnings don't affect validity
        assert result.warnings == ["Test warning"]

        result.add_warning("Another warning")
        assert result.warnings == ["Test warning", "Another warning"]

    def test_merge(self) -> None:
        """Test merging ValidationResults."""
        result1 = ValidationResult(
            is_valid=True,
            errors=["error1"],
            warnings=["warning1"],
            file_count=5,
            files_validated=[Path("file1.py")],
            validation_time=1.0,
        )

        result2 = ValidationResult(
            is_valid=False,
            errors=["error2"],
            warnings=["warning2"],
            file_count=3,
            files_validated=[Path("file2.py")],
            validation_time=0.5,
        )

        result1.merge(result2)

        assert not result1.is_valid  # False because result2 is invalid
        assert result1.errors == ["error1", "error2"]
        assert result1.warnings == ["warning1", "warning2"]
        assert result1.file_count == 8
        assert result1.files_validated == [Path("file1.py"), Path("file2.py")]
        assert result1.validation_time == 1.5

    def test_error_count(self) -> None:
        """Test error_count property."""
        result = ValidationResult(is_valid=True)
        assert result.error_count == 0

        result.errors = ["error1", "error2", "error3"]
        assert result.error_count == 3

    def test_warning_count(self) -> None:
        """Test warning_count property."""
        result = ValidationResult(is_valid=True)
        assert result.warning_count == 0

        result.warnings = ["warning1", "warning2"]
        assert result.warning_count == 2

    def test_get_summary(self) -> None:
        """Test get_summary method."""
        result = ValidationResult(
            is_valid=True,
            errors=[],
            warnings=["warning1", "warning2"],
            file_count=10,
            validation_time=2.5,
        )

        summary = result.get_summary()
        assert "Validation PASSED" in summary
        assert "Files validated: 10" in summary
        assert "Errors: 0" in summary
        assert "Warnings: 2" in summary
        assert "Time: 2.50s" in summary

        # Test failed validation
        result.is_valid = False
        result.errors = ["error1"]
        summary = result.get_summary()
        assert "Validation FAILED" in summary
        assert "Errors: 1" in summary
