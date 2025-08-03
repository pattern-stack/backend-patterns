"""Tests for Pattern Stack DomainRegistry."""

import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import yaml

from pattern_stack.core.exceptions import DomainConflictError, RegistryError, ValidationError
from pattern_stack.core.loader import AtomicLoader
from pattern_stack.core.registry import DomainRegistry
from pattern_stack.core.types import DomainConfig, LayerType


class TestDomainRegistry:
    """Test DomainRegistry class."""

    def test_singleton_pattern(self) -> None:
        """Test DomainRegistry follows singleton pattern."""
        registry1 = DomainRegistry()
        registry2 = DomainRegistry()
        assert registry1 is registry2

    def test_init(self) -> None:
        """Test DomainRegistry initialization."""
        # Clear any existing instance
        DomainRegistry._instance = None
        registry = DomainRegistry()
        assert hasattr(registry, "_domains")
        assert hasattr(registry, "_loaders")
        assert registry._domains == {}
        assert registry._loaders == {}

    def test_register_domain_success(self) -> None:
        """Test successful domain registration."""
        registry = DomainRegistry()
        registry.clear()  # Start fresh
        
        config = DomainConfig(name="test-domain", version="1.0.0")
        registry.register_domain(config)
        
        assert "test-domain" in registry._domains
        assert registry._domains["test-domain"] == config

    def test_register_domain_conflict(self) -> None:
        """Test domain registration conflict."""
        registry = DomainRegistry()
        registry.clear()
        
        config1 = DomainConfig(name="test-domain", version="1.0.0")
        config2 = DomainConfig(name="test-domain", version="2.0.0")
        
        registry.register_domain(config1)
        
        with pytest.raises(DomainConflictError) as exc_info:
            registry.register_domain(config2)
        
        assert "test-domain" in str(exc_info.value)
        assert "already registered" in str(exc_info.value)

    def test_register_domain_with_dependencies(self) -> None:
        """Test domain registration with dependencies."""
        registry = DomainRegistry()
        registry.clear()
        
        # Register dependency first
        dep_config = DomainConfig(name="base-domain", version="1.0.0")
        registry.register_domain(dep_config)
        
        # Register domain with dependency
        config = DomainConfig(
            name="test-domain",
            version="1.0.0",
            dependencies=["base-domain"]
        )
        registry.register_domain(config)
        
        assert "test-domain" in registry._domains

    def test_register_domain_missing_dependency(self) -> None:
        """Test domain registration with missing dependency."""
        registry = DomainRegistry()
        registry.clear()
        
        config = DomainConfig(
            name="test-domain",
            version="1.0.0",
            dependencies=["missing-domain"]
        )
        
        with pytest.raises(RegistryError) as exc_info:
            registry.register_domain(config)
        
        assert "depends on unregistered domain" in str(exc_info.value)
        assert "missing-domain" in str(exc_info.value)

    def test_register_domain_with_path(self) -> None:
        """Test domain registration with domain path."""
        registry = DomainRegistry()
        registry.clear()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            domain_path = Path(tmpdir)
            config = DomainConfig(name="test-domain", version="1.0.0")
            
            with patch.object(registry, "_validate_domain_structure"):
                with patch("pattern_stack.core.registry.AtomicLoader") as mock_loader_class:
                    mock_loader = MagicMock()
                    mock_loader_class.return_value = mock_loader
                    
                    registry.register_domain(config, domain_path=domain_path)
                    
                    assert "test-domain" in registry._loaders
                    assert registry._loaders["test-domain"] is mock_loader

    def test_unregister_domain_success(self) -> None:
        """Test successful domain unregistration."""
        registry = DomainRegistry()
        registry.clear()
        
        config = DomainConfig(name="test-domain", version="1.0.0")
        registry.register_domain(config)
        
        registry.unregister_domain("test-domain")
        assert "test-domain" not in registry._domains

    def test_unregister_domain_not_registered(self) -> None:
        """Test unregistering non-existent domain."""
        registry = DomainRegistry()
        registry.clear()
        
        with pytest.raises(RegistryError) as exc_info:
            registry.unregister_domain("nonexistent")
        
        assert "not registered" in str(exc_info.value)

    def test_unregister_domain_with_dependents(self) -> None:
        """Test unregistering domain with dependents."""
        registry = DomainRegistry()
        registry.clear()
        
        # Register base domain
        base_config = DomainConfig(name="base-domain", version="1.0.0")
        registry.register_domain(base_config)
        
        # Register dependent domain
        dep_config = DomainConfig(
            name="dependent-domain",
            version="1.0.0",
            dependencies=["base-domain"]
        )
        registry.register_domain(dep_config)
        
        # Try to unregister base domain
        with pytest.raises(RegistryError) as exc_info:
            registry.unregister_domain("base-domain")
        
        assert "Cannot unregister" in str(exc_info.value)
        assert "dependent-domain" in str(exc_info.value)

    def test_get_domain_exists(self) -> None:
        """Test getting existing domain."""
        registry = DomainRegistry()
        registry.clear()
        
        config = DomainConfig(name="test-domain", version="1.0.0")
        registry.register_domain(config)
        
        result = registry.get_domain("test-domain")
        assert result == config

    def test_get_domain_not_exists(self) -> None:
        """Test getting non-existent domain."""
        registry = DomainRegistry()
        registry.clear()
        
        with pytest.raises(RegistryError) as exc_info:
            registry.get_domain("nonexistent")
        
        assert "not registered" in str(exc_info.value)

    def test_list_domains(self) -> None:
        """Test listing registered domains."""
        registry = DomainRegistry()
        registry.clear()
        
        config1 = DomainConfig(name="domain1", version="1.0.0")
        config2 = DomainConfig(name="domain2", version="1.0.0")
        
        registry.register_domain(config1)
        registry.register_domain(config2)
        
        domains = registry.list_domains()
        assert sorted(domains) == ["domain1", "domain2"]

    def test_get_domain_loader(self) -> None:
        """Test getting domain loader."""
        registry = DomainRegistry()
        registry.clear()
        
        mock_loader = MagicMock()
        registry._loaders["test-domain"] = mock_loader
        
        result = registry.get_domain_loader("test-domain")
        assert result is mock_loader

    def test_get_domain_loader_not_exists(self) -> None:
        """Test getting non-existent domain loader."""
        registry = DomainRegistry()
        registry.clear()
        
        result = registry.get_domain_loader("nonexistent")
        assert result is None

    def test_validate_domain_structure_not_registered(self) -> None:
        """Test validating non-registered domain."""
        registry = DomainRegistry()
        registry.clear()
        
        with pytest.raises(RegistryError) as exc_info:
            registry.validate_domain_structure("nonexistent")
        
        assert "not registered" in str(exc_info.value)

    def test_validate_domain_structure_no_loader(self) -> None:
        """Test validating domain without loader."""
        registry = DomainRegistry()
        registry.clear()
        
        config = DomainConfig(name="test-domain", version="1.0.0")
        registry.register_domain(config)
        
        with pytest.raises(RegistryError) as exc_info:
            registry.validate_domain_structure("test-domain")
        
        assert "No loader registered" in str(exc_info.value)

    def test_validate_domain_structure_success(self) -> None:
        """Test successful domain structure validation."""
        registry = DomainRegistry()
        registry.clear()
        
        config = DomainConfig(
            name="test-domain",
            version="1.0.0",
            atoms={"atom1": {}}
        )
        registry.register_domain(config)
        
        # Mock loader
        mock_loader = MagicMock()
        mock_loader.list_components.return_value = {
            LayerType.ATOMS: ["atom1"]
        }
        registry._loaders["test-domain"] = mock_loader
        
        # Should not raise
        registry.validate_domain_structure("test-domain")

    def test_validate_domain_structure_missing_component(self) -> None:
        """Test domain structure validation with missing component."""
        registry = DomainRegistry()
        registry.clear()
        
        config = DomainConfig(
            name="test-domain",
            version="1.0.0",
            features={"missing_feature": {}}
        )
        registry.register_domain(config)
        
        # Mock loader without the declared feature
        mock_loader = MagicMock()
        mock_loader.list_components.return_value = {
            LayerType.FEATURES: ["other_feature"]
        }
        registry._loaders["test-domain"] = mock_loader
        
        with pytest.raises(ValidationError) as exc_info:
            registry.validate_domain_structure("test-domain")
        
        assert "missing_feature" in str(exc_info.value)
        assert "not found" in str(exc_info.value)

    def test_load_domain_config_yaml(self) -> None:
        """Test loading domain config from YAML file."""
        registry = DomainRegistry()
        
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            config_data = {
                "name": "test-domain",
                "version": "1.0.0",
                "description": "Test domain",
                "dependencies": ["base"]
            }
            yaml.dump(config_data, f)
            f.flush()
            
            config = registry.load_domain_config(Path(f.name))
            assert config.name == "test-domain"
            assert config.version == "1.0.0"
            assert config.description == "Test domain"
            assert config.dependencies == ["base"]
            
            Path(f.name).unlink()

    def test_load_domain_config_json(self) -> None:
        """Test loading domain config from JSON file."""
        registry = DomainRegistry()
        
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            config_data = {
                "name": "test-domain",
                "version": "1.0.0",
                "author": "Test Author"
            }
            json.dump(config_data, f)
            f.flush()
            
            config = registry.load_domain_config(Path(f.name))
            assert config.name == "test-domain"
            assert config.version == "1.0.0"
            assert config.author == "Test Author"
            
            Path(f.name).unlink()

    def test_load_domain_config_file_not_found(self) -> None:
        """Test loading config from non-existent file."""
        registry = DomainRegistry()
        
        with pytest.raises(RegistryError) as exc_info:
            registry.load_domain_config(Path("/nonexistent/file.yaml"))
        
        assert "not found" in str(exc_info.value)

    def test_load_domain_config_unsupported_format(self) -> None:
        """Test loading config from unsupported format."""
        registry = DomainRegistry()
        
        with tempfile.NamedTemporaryFile(suffix=".txt") as f:
            with pytest.raises(RegistryError) as exc_info:
                registry.load_domain_config(Path(f.name))
            
            assert "Unsupported configuration format" in str(exc_info.value)

    def test_load_domain_config_invalid_data(self) -> None:
        """Test loading invalid config data."""
        registry = DomainRegistry()
        
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            # Missing required fields
            yaml.dump({"description": "Invalid config"}, f)
            f.flush()
            
            with pytest.raises(ValidationError) as exc_info:
                registry.load_domain_config(Path(f.name))
            
            assert "Invalid domain configuration" in str(exc_info.value)
            
            Path(f.name).unlink()

    def test_resolve_dependencies_simple(self) -> None:
        """Test resolving simple dependencies."""
        registry = DomainRegistry()
        registry.clear()
        
        # Register domains
        config1 = DomainConfig(name="base", version="1.0.0")
        config2 = DomainConfig(name="middle", version="1.0.0", dependencies=["base"])
        config3 = DomainConfig(name="top", version="1.0.0", dependencies=["middle"])
        
        registry.register_domain(config1)
        registry.register_domain(config2)
        registry.register_domain(config3)
        
        # Resolve dependencies for top
        deps = registry.resolve_dependencies("top")
        assert deps == ["base", "middle", "top"]

    def test_resolve_dependencies_not_registered(self) -> None:
        """Test resolving dependencies for non-registered domain."""
        registry = DomainRegistry()
        registry.clear()
        
        with pytest.raises(RegistryError) as exc_info:
            registry.resolve_dependencies("nonexistent")
        
        assert "not registered" in str(exc_info.value)

    def test_resolve_dependencies_circular(self) -> None:
        """Test detecting circular dependencies."""
        registry = DomainRegistry()
        registry.clear()
        
        # Create circular dependency: A -> B -> C -> A
        config1 = DomainConfig(name="A", version="1.0.0", dependencies=["C"])
        config2 = DomainConfig(name="B", version="1.0.0", dependencies=["A"])
        config3 = DomainConfig(name="C", version="1.0.0", dependencies=["B"])
        
        registry.register_domain(config1, validate=False)
        registry.register_domain(config2, validate=False)
        registry.register_domain(config3, validate=False)
        
        with pytest.raises(RegistryError) as exc_info:
            registry.resolve_dependencies("A")
        
        assert "Circular dependency detected" in str(exc_info.value)

    def test_get_domain_info(self) -> None:
        """Test getting domain information."""
        registry = DomainRegistry()
        registry.clear()
        
        # Register base domain first
        base_config = DomainConfig(name="base", version="1.0.0")
        registry.register_domain(base_config)
        
        config = DomainConfig(
            name="test-domain",
            version="1.0.0",
            description="Test description",
            author="Test Author",
            dependencies=["base"]
        )
        registry.register_domain(config)
        
        # Mock loader
        mock_loader = MagicMock()
        mock_loader.list_components.return_value = {
            LayerType.ATOMS: ["atom1", "atom2"],
            LayerType.FEATURES: ["feature1"]
        }
        registry._loaders["test-domain"] = mock_loader
        
        info = registry.get_domain_info("test-domain")
        
        assert info["name"] == "test-domain"
        assert info["version"] == "1.0.0"
        assert info["description"] == "Test description"
        assert info["author"] == "Test Author"
        assert info["dependencies"] == ["base"]
        assert info["components"]["atoms"] == ["atom1", "atom2"]
        assert info["components"]["features"] == ["feature1"]

    def test_validate_domain_structure_private(self) -> None:
        """Test _validate_domain_structure private method."""
        registry = DomainRegistry()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            domain_path = Path(tmpdir)
            config = DomainConfig(name="test", version="1.0.0")
            
            # Test non-existent path
            with pytest.raises(ValidationError) as exc_info:
                registry._validate_domain_structure(config, Path("/nonexistent"))
            assert "does not exist" in str(exc_info.value)
            
            # Test file instead of directory
            file_path = domain_path / "file.txt"
            file_path.write_text("test")
            with pytest.raises(ValidationError) as exc_info:
                registry._validate_domain_structure(config, file_path)
            assert "not a directory" in str(exc_info.value)
            
            # Test directory without layer directories
            with pytest.raises(ValidationError) as exc_info:
                registry._validate_domain_structure(config, domain_path)
            assert "no layer directories" in str(exc_info.value)
            
            # Test with at least one layer directory
            (domain_path / "atoms").mkdir()
            # Should not raise
            registry._validate_domain_structure(config, domain_path)

    def test_clear(self) -> None:
        """Test clearing the registry."""
        registry = DomainRegistry()
        
        # Add some data
        config = DomainConfig(name="test", version="1.0.0")
        registry.register_domain(config)
        registry._loaders["test"] = MagicMock()
        
        # Clear
        registry.clear()
        
        assert registry._domains == {}
        assert registry._loaders == {}