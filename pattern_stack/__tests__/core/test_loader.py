"""Tests for Pattern Stack AtomicLoader."""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pattern_stack.core.exceptions import ComponentNotFoundError, LoaderError
from pattern_stack.core.loader import AtomicLoader
from pattern_stack.core.types import ComponentMetadata, LayerType


class TestAtomicLoader:
    """Test AtomicLoader class."""

    def test_init_with_defaults(self) -> None:
        """Test AtomicLoader initialization with defaults."""
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = AtomicLoader(root_path=Path(tmpdir), auto_discover=False)
            assert loader.root_path == Path(tmpdir)
            assert loader.package_name == "pattern_stack"
            assert loader._components == {layer: {} for layer in LayerType}
            assert loader._loaded_modules == {}

    def test_init_with_auto_discover(self) -> None:
        """Test AtomicLoader with auto_discover enabled."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a simple structure
            package_dir = Path(tmpdir) / "pattern_stack"
            atoms_dir = package_dir / "atoms"
            atoms_dir.mkdir(parents=True)
            
            # Create a simple atom module
            (atoms_dir / "__init__.py").write_text("")
            (atoms_dir / "test_atom.py").write_text('"""Test atom."""')
            
            with patch.object(AtomicLoader, "discover_all") as mock_discover:
                loader = AtomicLoader(root_path=Path(tmpdir), auto_discover=True)
                mock_discover.assert_called_once()

    def test_discover_all(self) -> None:
        """Test discover_all method."""
        loader = AtomicLoader(auto_discover=False)
        with patch.object(loader, "discover_layer") as mock_discover:
            loader.discover_all()
            assert mock_discover.call_count == len(LayerType)
            for layer in LayerType:
                mock_discover.assert_any_call(layer)

    def test_discover_layer_nonexistent_path(self) -> None:
        """Test discover_layer with non-existent path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = AtomicLoader(root_path=Path(tmpdir), auto_discover=False)
            result = loader.discover_layer(LayerType.ATOMS)
            assert result == {}

    def test_discover_layer_with_packages(self) -> None:
        """Test discover_layer with package discovery."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create structure
            package_dir = Path(tmpdir) / "pattern_stack"
            atoms_dir = package_dir / "atoms"
            test_package = atoms_dir / "test_package"
            test_package.mkdir(parents=True)
            
            # Create package files
            (test_package / "__init__.py").write_text('"""Test package."""')
            
            loader = AtomicLoader(root_path=Path(tmpdir), auto_discover=False)
            with patch.object(loader, "_discover_package") as mock_discover:
                mock_discover.return_value = ComponentMetadata(
                    name="test_package",
                    layer=LayerType.ATOMS,
                    module_path="pattern_stack.atoms.test_package",
                    file_path=test_package,
                )
                
                result = loader.discover_layer(LayerType.ATOMS)
                assert "test_package" in result
                assert result["test_package"].name == "test_package"

    def test_discover_layer_with_modules(self) -> None:
        """Test discover_layer with module discovery."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create structure
            package_dir = Path(tmpdir) / "pattern_stack"
            features_dir = package_dir / "features"
            features_dir.mkdir(parents=True)
            
            # Create module file
            (features_dir / "test_module.py").write_text('"""Test module."""')
            
            loader = AtomicLoader(root_path=Path(tmpdir), auto_discover=False)
            with patch.object(loader, "_discover_module") as mock_discover:
                mock_discover.return_value = ComponentMetadata(
                    name="test_module",
                    layer=LayerType.FEATURES,
                    module_path="pattern_stack.features.test_module",
                    file_path=features_dir / "test_module.py",
                )
                
                result = loader.discover_layer(LayerType.FEATURES)
                assert "test_module" in result

    def test_discover_atoms(self) -> None:
        """Test discover_atoms method."""
        loader = AtomicLoader(auto_discover=False)
        with patch.object(loader, "discover_layer") as mock_discover:
            mock_discover.return_value = {"test": ComponentMetadata(
                name="test",
                layer=LayerType.ATOMS,
                module_path="test",
                file_path=Path("test.py"),
            )}
            result = loader.discover_atoms()
            mock_discover.assert_called_once_with(LayerType.ATOMS)
            assert "test" in result

    def test_discover_features(self) -> None:
        """Test discover_features method."""
        loader = AtomicLoader(auto_discover=False)
        with patch.object(loader, "discover_layer") as mock_discover:
            mock_discover.return_value = {}
            result = loader.discover_features()
            mock_discover.assert_called_once_with(LayerType.FEATURES)

    def test_discover_molecules(self) -> None:
        """Test discover_molecules method."""
        loader = AtomicLoader(auto_discover=False)
        with patch.object(loader, "discover_layer") as mock_discover:
            mock_discover.return_value = {}
            result = loader.discover_molecules()
            mock_discover.assert_called_once_with(LayerType.MOLECULES)

    def test_discover_organisms(self) -> None:
        """Test discover_organisms method."""
        loader = AtomicLoader(auto_discover=False)
        with patch.object(loader, "discover_layer") as mock_discover:
            mock_discover.return_value = {}
            result = loader.discover_organisms()
            mock_discover.assert_called_once_with(LayerType.ORGANISMS)

    def test_get_component_exists(self) -> None:
        """Test get_component when component exists."""
        loader = AtomicLoader(auto_discover=False)
        metadata = ComponentMetadata(
            name="test",
            layer=LayerType.ATOMS,
            module_path="test",
            file_path=Path("test.py"),
        )
        loader._components[LayerType.ATOMS]["test"] = metadata
        
        result = loader.get_component(LayerType.ATOMS, "test")
        assert result == metadata

    def test_get_component_not_found(self) -> None:
        """Test get_component when component doesn't exist."""
        loader = AtomicLoader(auto_discover=False)
        
        with pytest.raises(ComponentNotFoundError) as exc_info:
            loader.get_component(LayerType.ATOMS, "nonexistent")
        
        assert "nonexistent" in str(exc_info.value)
        assert "atoms" in str(exc_info.value)

    def test_load_component_cached(self) -> None:
        """Test load_component returns cached module."""
        loader = AtomicLoader(auto_discover=False)
        metadata = ComponentMetadata(
            name="test",
            layer=LayerType.ATOMS,
            module_path="test.module",
            file_path=Path("test.py"),
        )
        loader._components[LayerType.ATOMS]["test"] = metadata
        
        # Pre-cache a module
        mock_module = MagicMock()
        loader._loaded_modules["test.module"] = mock_module
        
        result = loader.load_component(LayerType.ATOMS, "test")
        assert result is mock_module

    def test_load_component_import_success(self) -> None:
        """Test load_component successfully imports module."""
        loader = AtomicLoader(auto_discover=False)
        metadata = ComponentMetadata(
            name="test",
            layer=LayerType.ATOMS,
            module_path="pattern_stack.atoms.data",
            file_path=Path("test.py"),
        )
        loader._components[LayerType.ATOMS]["test"] = metadata
        
        with patch("importlib.import_module") as mock_import:
            mock_module = MagicMock()
            mock_import.return_value = mock_module
            
            result = loader.load_component(LayerType.ATOMS, "test")
            mock_import.assert_called_once_with("pattern_stack.atoms.data")
            assert result is mock_module
            assert loader._loaded_modules["pattern_stack.atoms.data"] is mock_module

    def test_load_component_import_error(self) -> None:
        """Test load_component handles import errors."""
        loader = AtomicLoader(auto_discover=False)
        metadata = ComponentMetadata(
            name="test",
            layer=LayerType.ATOMS,
            module_path="nonexistent.module",
            file_path=Path("test.py"),
        )
        loader._components[LayerType.ATOMS]["test"] = metadata
        
        with patch("importlib.import_module") as mock_import:
            mock_import.side_effect = ImportError("Module not found")
            
            with pytest.raises(LoaderError) as exc_info:
                loader.load_component(LayerType.ATOMS, "test")
            
            assert "Failed to import component 'test'" in str(exc_info.value)
            assert "nonexistent.module" in str(exc_info.value)

    def test_register_plugin_path_not_exists(self) -> None:
        """Test register_plugin with non-existent path."""
        loader = AtomicLoader(auto_discover=False)
        
        with pytest.raises(LoaderError) as exc_info:
            loader.register_plugin(Path("/nonexistent/path"), "test-domain")
        
        assert "Plugin path does not exist" in str(exc_info.value)

    def test_register_plugin_success(self) -> None:
        """Test successful plugin registration."""
        with tempfile.TemporaryDirectory() as tmpdir:
            plugin_path = Path(tmpdir)
            atoms_dir = plugin_path / "atoms"
            test_atom = atoms_dir / "test_atom"
            test_atom.mkdir(parents=True)
            (test_atom / "__init__.py").write_text("")
            
            loader = AtomicLoader(auto_discover=False)
            
            with patch.object(loader, "_discover_package") as mock_discover:
                mock_discover.return_value = ComponentMetadata(
                    name="test_atom",
                    layer=LayerType.ATOMS,
                    module_path="test.atoms.test_atom",
                    file_path=test_atom,
                )
                
                loader.register_plugin(plugin_path, "test-domain")
                
                # Check that component was registered with domain prefix
                assert "test-domain.test_atom" in loader._components[LayerType.ATOMS]

    def test_list_components_all_layers(self) -> None:
        """Test list_components returns all layers."""
        loader = AtomicLoader(auto_discover=False)
        
        # Add some test components
        loader._components[LayerType.ATOMS]["atom1"] = MagicMock()
        loader._components[LayerType.FEATURES]["feature1"] = MagicMock()
        
        result = loader.list_components()
        
        assert LayerType.ATOMS in result
        assert LayerType.FEATURES in result
        assert LayerType.MOLECULES in result
        assert LayerType.ORGANISMS in result
        assert result[LayerType.ATOMS] == ["atom1"]
        assert result[LayerType.FEATURES] == ["feature1"]

    def test_list_components_single_layer(self) -> None:
        """Test list_components with specific layer."""
        loader = AtomicLoader(auto_discover=False)
        loader._components[LayerType.ATOMS]["atom1"] = MagicMock()
        loader._components[LayerType.ATOMS]["atom2"] = MagicMock()
        
        result = loader.list_components(LayerType.ATOMS)
        
        assert result == {LayerType.ATOMS: ["atom1", "atom2"]}

    def test_extract_metadata_with_docstring(self) -> None:
        """Test _extract_metadata extracts docstring."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write('"""This is a test module."""\n')
            f.write('__all__ = ["export1", "export2"]\n')
            f.flush()
            
            loader = AtomicLoader(auto_discover=False)
            metadata = loader._extract_metadata(Path(f.name))
            
            assert metadata["description"] == "This is a test module."
            assert metadata["__all__"] == ["export1", "export2"]
            
            Path(f.name).unlink()

    def test_extract_metadata_parse_error(self) -> None:
        """Test _extract_metadata handles parse errors gracefully."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write("invalid python syntax !!!")
            f.flush()
            
            loader = AtomicLoader(auto_discover=False)
            metadata = loader._extract_metadata(Path(f.name))
            
            assert metadata == {}  # Should return empty dict on error
            
            Path(f.name).unlink()

    def test_has_component_exists(self) -> None:
        """Test has method when component exists."""
        loader = AtomicLoader(auto_discover=False)
        loader._components[LayerType.ATOMS]["test"] = MagicMock()
        
        assert loader.has(LayerType.ATOMS, "test")

    def test_has_component_not_exists(self) -> None:
        """Test has method when component doesn't exist."""
        loader = AtomicLoader(auto_discover=False)
        
        assert not loader.has(LayerType.ATOMS, "nonexistent")

    def test_require_all_exist(self) -> None:
        """Test require method when all components exist."""
        loader = AtomicLoader(auto_discover=False)
        loader._components[LayerType.ATOMS]["comp1"] = MagicMock()
        loader._components[LayerType.ATOMS]["comp2"] = MagicMock()
        
        # Should not raise
        loader.require(LayerType.ATOMS, "comp1", "comp2")

    def test_require_some_missing(self) -> None:
        """Test require method when some components are missing."""
        loader = AtomicLoader(auto_discover=False)
        loader._components[LayerType.ATOMS]["comp1"] = MagicMock()
        
        with pytest.raises(ComponentNotFoundError) as exc_info:
            loader.require(LayerType.ATOMS, "comp1", "comp2", "comp3")
        
        assert "comp2" in str(exc_info.value)
        assert "comp3" in str(exc_info.value)
        assert "atoms" in str(exc_info.value)

    def test_discover_package_no_init(self) -> None:
        """Test _discover_package when __init__.py doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            package_path = Path(tmpdir) / "test_package"
            package_path.mkdir()
            
            loader = AtomicLoader(root_path=Path(tmpdir), auto_discover=False)
            result = loader._discover_package(package_path, LayerType.ATOMS)
            
            assert result is None

    def test_discover_package_with_metadata(self) -> None:
        """Test _discover_package extracts metadata correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            package_path = Path(tmpdir) / "test_package"
            package_path.mkdir()
            (package_path / "__init__.py").write_text(
                '"""Test package description."""\n'
                '__version__ = "1.0.0"\n'
                '__author__ = "Test Author"\n'
            )
            
            loader = AtomicLoader(root_path=Path(tmpdir), auto_discover=False)
            
            with patch.object(loader, "_extract_metadata") as mock_extract:
                mock_extract.return_value = {
                    "description": "Test package description.",
                    "version": "1.0.0",
                    "author": "Test Author",
                }
                
                result = loader._discover_package(package_path, LayerType.ATOMS)
                
                assert result is not None
                assert result.name == "test_package"
                assert result.layer == LayerType.ATOMS
                assert result.description == "Test package description."
                assert result.version == "1.0.0"

    def test_discover_module_with_metadata(self) -> None:
        """Test _discover_module extracts metadata correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            module_path = Path(tmpdir) / "test_module.py"
            module_path.write_text('"""Module description."""')
            
            loader = AtomicLoader(root_path=Path(tmpdir), auto_discover=False)
            
            with patch.object(loader, "_extract_metadata") as mock_extract:
                mock_extract.return_value = {
                    "description": "Module description.",
                    "dependencies": ["dep1", "dep2"],
                }
                
                result = loader._discover_module(module_path, LayerType.FEATURES)
                
                assert result is not None
                assert result.name == "test_module"
                assert result.layer == LayerType.FEATURES
                assert result.description == "Module description."
                assert result.dependencies == ["dep1", "dep2"]