"""Tests for SeedRegistry operations."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.seeding.registry import SeedRegistry


@pytest.mark.unit
@pytest.mark.asyncio
class TestSeedRegistry:
    """Test SeedRegistry CRUD operations."""

    async def test_register_and_lookup(self, db: AsyncSession):
        """Register an entry and lookup returns the UUID."""
        seed_key = f"test:register-{uuid4().hex[:8]}"
        entity_type = "TestEntity"
        entity_id = uuid4()

        # Register the entry
        entry = await SeedRegistry.register(
            db,
            seed_key=seed_key,
            entity_type=entity_type,
            entity_id=entity_id,
        )

        assert entry.seed_key == seed_key
        assert entry.entity_type == entity_type
        assert entry.entity_id == entity_id

        # Lookup should return the entity_id
        result = await SeedRegistry.lookup(db, seed_key)
        assert result == entity_id

    async def test_lookup_not_found(self, db: AsyncSession):
        """Lookup returns None for missing key."""
        result = await SeedRegistry.lookup(db, "nonexistent:key")
        assert result is None

    async def test_exists(self, db: AsyncSession):
        """Check existence of seed_key."""
        seed_key = f"test:exists-{uuid4().hex[:8]}"
        entity_id = uuid4()

        # Should not exist initially
        assert not await SeedRegistry.exists(db, seed_key)

        # Register it
        await SeedRegistry.register(
            db,
            seed_key=seed_key,
            entity_type="TestEntity",
            entity_id=entity_id,
        )

        # Should exist now
        assert await SeedRegistry.exists(db, seed_key)

    async def test_unregister(self, db: AsyncSession):
        """Remove entry from registry."""
        seed_key = f"test:unregister-{uuid4().hex[:8]}"
        entity_id = uuid4()

        # Register it
        await SeedRegistry.register(
            db,
            seed_key=seed_key,
            entity_type="TestEntity",
            entity_id=entity_id,
        )

        # Verify it exists
        assert await SeedRegistry.exists(db, seed_key)

        # Unregister it
        result = await SeedRegistry.unregister(db, seed_key)
        assert result is True

        # Should not exist anymore
        assert not await SeedRegistry.exists(db, seed_key)

        # Unregistering again should return False
        result = await SeedRegistry.unregister(db, seed_key)
        assert result is False

    async def test_reverse_lookup(self, db: AsyncSession):
        """Find seed_key from entity type and ID."""
        seed_key = f"test:reverse-{uuid4().hex[:8]}"
        entity_type = "TestEntity"
        entity_id = uuid4()

        # Register it
        await SeedRegistry.register(
            db,
            seed_key=seed_key,
            entity_type=entity_type,
            entity_id=entity_id,
        )

        # Reverse lookup should find it
        result = await SeedRegistry.reverse_lookup(db, entity_type, entity_id)
        assert result == seed_key

        # With wrong entity_type should not find it
        result = await SeedRegistry.reverse_lookup(db, "WrongType", entity_id)
        assert result is None

    async def test_clear_source(self, db: AsyncSession):
        """Clear all entries from a source file."""
        source_file = f"test/seeds/clear-{uuid4().hex[:8]}.yaml"

        # Register multiple entries from the same source
        entries = []
        for i in range(3):
            seed_key = f"test:clear-{i}-{uuid4().hex[:8]}"
            entity_id = uuid4()
            await SeedRegistry.register(
                db,
                seed_key=seed_key,
                entity_type="TestEntity",
                entity_id=entity_id,
                source_file=source_file,
            )
            entries.append(seed_key)

        # Verify all exist
        for seed_key in entries:
            assert await SeedRegistry.exists(db, seed_key)

        # Clear the source
        count = await SeedRegistry.clear_source(db, source_file)
        assert count == 3

        # All should be gone
        for seed_key in entries:
            assert not await SeedRegistry.exists(db, seed_key)

    async def test_get_by_type(self, db: AsyncSession):
        """Filter registry entries by entity type."""
        entity_type = f"TestEntity-{uuid4().hex[:8]}"

        # Register entries of this type
        for i in range(2):
            await SeedRegistry.register(
                db,
                seed_key=f"test:type-{i}-{uuid4().hex[:8]}",
                entity_type=entity_type,
                entity_id=uuid4(),
            )

        # Get all entries for this type
        entries = await SeedRegistry.get_by_type(db, entity_type)
        assert len(entries) == 2
        assert all(e.entity_type == entity_type for e in entries)

    async def test_register_with_metadata(self, db: AsyncSession):
        """Register entry with source_file and seeded_by metadata."""
        seed_key = f"test:metadata-{uuid4().hex[:8]}"
        entity_id = uuid4()
        source_file = "seeds/test.yaml"
        seeded_by = "test_user"

        entry = await SeedRegistry.register(
            db,
            seed_key=seed_key,
            entity_type="TestEntity",
            entity_id=entity_id,
            source_file=source_file,
            seeded_by=seeded_by,
        )

        assert entry.source_file == source_file
        assert entry.seeded_by == seeded_by
        assert isinstance(entry.seeded_at, datetime)
        # Check that seeded_at is recent (within last minute)
        assert (datetime.now(UTC) - entry.seeded_at).total_seconds() < 60

    async def test_get_by_source(self, db: AsyncSession):
        """Get all entries from a specific source file."""
        source_file = f"test/seeds/source-{uuid4().hex[:8]}.yaml"

        # Register entries from this source
        seed_keys = []
        for i in range(2):
            seed_key = f"test:source-{i}-{uuid4().hex[:8]}"
            await SeedRegistry.register(
                db,
                seed_key=seed_key,
                entity_type="TestEntity",
                entity_id=uuid4(),
                source_file=source_file,
            )
            seed_keys.append(seed_key)

        # Get entries by source
        entries = await SeedRegistry.get_by_source(db, source_file)
        assert len(entries) == 2
        assert all(e.source_file == source_file for e in entries)
        returned_keys = {e.seed_key for e in entries}
        assert returned_keys == set(seed_keys)
