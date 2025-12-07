"""Tests for seed file loaders (YAML, JSON, CSV)."""

from dataclasses import dataclass
from typing import ClassVar
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.seeding.context import SeedContext
from pattern_stack.atoms.seeding.loaders.csv_loader import (
    load_csv,
    load_csv_with_spec,
    parse_csv_string,
)
from pattern_stack.atoms.seeding.loaders.json_loader import (
    load_json_with_specs,
)
from pattern_stack.atoms.seeding.loaders.yaml_loader import (
    load_yaml_with_specs,
    parse_yaml_string,
    register_spec,
)
from pattern_stack.atoms.seeding.spec import SeedSpec


# Test SeedSpec classes
@dataclass
class ProductSeed(SeedSpec):
    """Test product seed spec."""

    entity_type: ClassVar[str] = "Product"

    name: str
    price: str  # Will be coerced to Decimal in real usage

    async def create(self, ctx: SeedContext) -> UUID:
        """Mock creation."""
        return uuid4()


@dataclass
class CategorySeed(SeedSpec):
    """Test category seed spec."""

    entity_type: ClassVar[str] = "Category"

    name: str

    async def create(self, ctx: SeedContext) -> UUID:
        """Mock creation."""
        return uuid4()


@pytest.fixture
def temp_seed_dir(tmp_path):
    """Create a temporary directory for seed files."""
    seed_dir = tmp_path / "seeds"
    seed_dir.mkdir()
    return seed_dir


@pytest.mark.unit
class TestYAMLLoader:
    """Test YAML seed file loading."""

    def test_load_yaml_basic(self, temp_seed_dir):
        """Load basic YAML seed file."""
        # Create a YAML seed file
        yaml_content = """
products:
  - seed_key: product:1
    name: Widget
    price: "19.99"
  - seed_key: product:2
    name: Gadget
    price: "29.99"
"""
        yaml_file = temp_seed_dir / "products.yaml"
        yaml_file.write_text(yaml_content)

        # Register spec
        specs = {"products": ProductSeed}

        # Load the file
        plan = load_yaml_with_specs(yaml_file, specs)

        assert len(plan.specs) == 2
        assert plan.specs[0].seed_key == "product:1"
        assert plan.specs[0].name == "Widget"
        assert plan.specs[1].seed_key == "product:2"
        assert plan.specs[1].name == "Gadget"

    def test_load_yaml_multiple_entity_types(self, temp_seed_dir):
        """Load YAML with multiple entity types."""
        yaml_content = """
categories:
  - seed_key: category:electronics
    name: Electronics

products:
  - seed_key: product:laptop
    name: Laptop
    price: "999.99"
"""
        yaml_file = temp_seed_dir / "mixed.yaml"
        yaml_file.write_text(yaml_content)

        specs = {"categories": CategorySeed, "products": ProductSeed}

        plan = load_yaml_with_specs(yaml_file, specs)

        assert len(plan.specs) == 2
        assert plan.specs[0].seed_key == "category:electronics"
        assert plan.specs[1].seed_key == "product:laptop"

    def test_load_yaml_with_metadata(self, temp_seed_dir):
        """Load YAML with _meta section (ignored)."""
        yaml_content = """
_meta:
  version: "1.0"
  description: "Test seeds"

products:
  - seed_key: product:test
    name: Test Product
    price: "9.99"
"""
        yaml_file = temp_seed_dir / "meta.yaml"
        yaml_file.write_text(yaml_content)

        specs = {"products": ProductSeed}
        plan = load_yaml_with_specs(yaml_file, specs)

        # Only the product should be loaded, not _meta
        assert len(plan.specs) == 1
        assert plan.specs[0].seed_key == "product:test"

    def test_yaml_missing_seed_key_raises(self, temp_seed_dir):
        """Missing seed_key raises ValueError."""
        yaml_content = """
products:
  - name: No Key Product
    price: "9.99"
"""
        yaml_file = temp_seed_dir / "no_key.yaml"
        yaml_file.write_text(yaml_content)

        specs = {"products": ProductSeed}

        with pytest.raises(ValueError, match="Missing 'seed_key'"):
            load_yaml_with_specs(yaml_file, specs)

    def test_yaml_unknown_entity_raises(self, temp_seed_dir):
        """Unknown entity type raises ValueError."""
        yaml_content = """
unknown_type:
  - seed_key: test:unknown
    name: Unknown
"""
        yaml_file = temp_seed_dir / "unknown.yaml"
        yaml_file.write_text(yaml_content)

        specs = {"products": ProductSeed}

        with pytest.raises(ValueError, match="Unknown entity type"):
            load_yaml_with_specs(yaml_file, specs)

    def test_parse_yaml_string(self):
        """Parse YAML from string."""
        yaml_content = """
products:
  - seed_key: product:string
    name: String Product
    price: "5.99"
"""
        specs = {"products": ProductSeed}
        plan = parse_yaml_string(yaml_content, specs)

        assert len(plan.specs) == 1
        assert plan.specs[0].seed_key == "product:string"

    def test_register_spec(self):
        """Register spec globally."""
        # Register a spec
        register_spec("test_products", ProductSeed)

        # Clean up after test
        from pattern_stack.atoms.seeding.loaders.yaml_loader import _SPEC_REGISTRY

        assert "test_products" in _SPEC_REGISTRY
        del _SPEC_REGISTRY["test_products"]


@pytest.mark.unit
class TestJSONLoader:
    """Test JSON seed file loading."""

    def test_load_json_basic(self, temp_seed_dir):
        """Load basic JSON seed file."""
        import json

        json_content = {
            "products": [
                {"seed_key": "product:1", "name": "Widget", "price": "19.99"},
                {"seed_key": "product:2", "name": "Gadget", "price": "29.99"},
            ]
        }
        json_file = temp_seed_dir / "products.json"
        json_file.write_text(json.dumps(json_content))

        specs = {"products": ProductSeed}
        plan = load_json_with_specs(json_file, specs)

        assert len(plan.specs) == 2
        assert plan.specs[0].seed_key == "product:1"
        assert plan.specs[1].seed_key == "product:2"

    def test_load_json_multiple_types(self, temp_seed_dir):
        """Load JSON with multiple entity types."""
        import json

        json_content = {
            "categories": [{"seed_key": "category:books", "name": "Books"}],
            "products": [
                {"seed_key": "product:novel", "name": "Novel", "price": "12.99"}
            ],
        }
        json_file = temp_seed_dir / "mixed.json"
        json_file.write_text(json.dumps(json_content))

        specs = {"categories": CategorySeed, "products": ProductSeed}
        plan = load_json_with_specs(json_file, specs)

        assert len(plan.specs) == 2

    def test_json_missing_seed_key_raises(self, temp_seed_dir):
        """Missing seed_key raises ValueError."""
        import json

        json_content = {"products": [{"name": "No Key", "price": "9.99"}]}
        json_file = temp_seed_dir / "no_key.json"
        json_file.write_text(json.dumps(json_content))

        specs = {"products": ProductSeed}

        with pytest.raises(ValueError, match="Missing 'seed_key'"):
            load_json_with_specs(json_file, specs)


@pytest.mark.unit
class TestCSVLoader:
    """Test CSV seed file loading."""

    def test_load_csv_basic(self, temp_seed_dir):
        """Load basic CSV seed file."""
        csv_content = """seed_key,name,price
product:1,Widget,19.99
product:2,Gadget,29.99
"""
        csv_file = temp_seed_dir / "products.csv"
        csv_file.write_text(csv_content)

        # CSV loader infers entity type from filename
        plan = load_csv_with_spec(csv_file, "products", ProductSeed)

        assert len(plan.specs) == 2
        assert plan.specs[0].seed_key == "product:1"
        assert plan.specs[0].name == "Widget"
        assert plan.specs[1].seed_key == "product:2"

    def test_load_csv_empty_values(self, temp_seed_dir):
        """CSV loader converts empty strings to None."""
        csv_content = """seed_key,name,price
product:1,Widget,
product:2,Gadget,29.99
"""
        csv_file = temp_seed_dir / "partial.csv"
        csv_file.write_text(csv_content)

        plan = load_csv_with_spec(csv_file, "products", ProductSeed)

        assert len(plan.specs) == 2
        # Empty price should be None (handled by spec defaults)
        assert plan.specs[0].name == "Widget"

    def test_csv_missing_seed_key_column_raises(self, temp_seed_dir):
        """CSV without seed_key column raises ValueError."""
        csv_content = """name,price
Widget,19.99
"""
        csv_file = temp_seed_dir / "no_key.csv"
        csv_file.write_text(csv_content)

        with pytest.raises(ValueError, match="must have a 'seed_key' column"):
            load_csv_with_spec(csv_file, "products", ProductSeed)

    def test_csv_skips_empty_rows(self, temp_seed_dir):
        """CSV loader skips rows with empty seed_key."""
        csv_content = """seed_key,name,price
product:1,Widget,19.99

product:2,Gadget,29.99
"""
        csv_file = temp_seed_dir / "empty_rows.csv"
        csv_file.write_text(csv_content)

        plan = load_csv_with_spec(csv_file, "products", ProductSeed)

        # Should only load 2 rows (empty row skipped)
        assert len(plan.specs) == 2

    def test_parse_csv_string(self):
        """Parse CSV from string."""
        csv_content = """seed_key,name,price
product:string,String Product,5.99
"""
        plan = parse_csv_string(csv_content, "products", ProductSeed)

        assert len(plan.specs) == 1
        assert plan.specs[0].seed_key == "product:string"

    def test_load_csv_infers_entity_type_from_filename(self, temp_seed_dir):
        """CSV loader uses filename stem as entity type."""
        csv_content = """seed_key,name,price
product:1,Widget,19.99
"""
        # Filename is "products.csv" -> entity type "products"
        csv_file = temp_seed_dir / "products.csv"
        csv_file.write_text(csv_content)

        # Register spec with matching entity type
        from pattern_stack.atoms.seeding.loaders.yaml_loader import _SPEC_REGISTRY

        _SPEC_REGISTRY["products"] = ProductSeed

        try:
            plan = load_csv(csv_file)
            assert len(plan.specs) == 1
            assert plan.specs[0].seed_key == "product:1"
        finally:
            # Clean up registry
            if "products" in _SPEC_REGISTRY:
                del _SPEC_REGISTRY["products"]


@pytest.mark.unit
class TestLoaderErrors:
    """Test error handling across loaders."""

    def test_yaml_invalid_format_raises(self, temp_seed_dir):
        """Invalid YAML format raises ValueError."""
        yaml_content = "not a dict"
        yaml_file = temp_seed_dir / "invalid.yaml"
        yaml_file.write_text(yaml_content)

        specs = {"products": ProductSeed}

        with pytest.raises(ValueError, match="Invalid format.*expected a mapping"):
            load_yaml_with_specs(yaml_file, specs)

    def test_json_invalid_format_raises(self, temp_seed_dir):
        """Invalid JSON format raises ValueError."""
        import json

        json_content = "not a dict"
        json_file = temp_seed_dir / "invalid.json"
        json_file.write_text(json.dumps(json_content))

        specs = {"products": ProductSeed}

        with pytest.raises(ValueError, match="Invalid format.*expected an object"):
            load_json_with_specs(json_file, specs)

    def test_yaml_items_not_list_raises(self, temp_seed_dir):
        """Entity items not a list raises ValueError."""
        yaml_content = """
products: not_a_list
"""
        yaml_file = temp_seed_dir / "not_list.yaml"
        yaml_file.write_text(yaml_content)

        specs = {"products": ProductSeed}

        with pytest.raises(ValueError, match="must be a list"):
            load_yaml_with_specs(yaml_file, specs)


@pytest.mark.unit
@pytest.mark.asyncio
class TestLoadersIntegration:
    """Integration tests for loaders with SeedContext."""

    async def test_yaml_end_to_end(self, temp_seed_dir, db: AsyncSession):
        """Load YAML and execute through context."""
        yaml_content = """
products:
  - seed_key: product:yaml-e2e
    name: YAML Product
    price: "99.99"
"""
        yaml_file = temp_seed_dir / "e2e.yaml"
        yaml_file.write_text(yaml_content)

        specs = {"products": ProductSeed}
        plan = load_yaml_with_specs(yaml_file, specs)

        async with SeedContext(db) as ctx:
            await plan.execute(ctx)

        # Verify product was registered
        from pattern_stack.atoms.seeding.registry import SeedRegistry

        entity_id = await SeedRegistry.lookup(db, "product:yaml-e2e")
        assert entity_id is not None

    async def test_csv_end_to_end(self, temp_seed_dir, db: AsyncSession):
        """Load CSV and execute through context."""
        csv_content = """seed_key,name,price
product:csv-e2e,CSV Product,49.99
"""
        csv_file = temp_seed_dir / "e2e.csv"
        csv_file.write_text(csv_content)

        plan = load_csv_with_spec(csv_file, "products", ProductSeed)

        async with SeedContext(db) as ctx:
            await plan.execute(ctx)

        # Verify product was registered
        from pattern_stack.atoms.seeding.registry import SeedRegistry

        entity_id = await SeedRegistry.lookup(db, "product:csv-e2e")
        assert entity_id is not None
