"""Tests for SeedContext."""

from dataclasses import dataclass
from typing import ClassVar
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.seeding.context import (
    SYSTEM_SERVICE_ACCOUNT,
    SeedContext,
    is_service_account,
)
from pattern_stack.atoms.seeding.registry import SeedRegistry
from pattern_stack.atoms.seeding.spec import SeedPlan, SeedSpec


# Test SeedSpec for context tests
@dataclass
class MockEntitySeed(SeedSpec):
    """Mock seed spec for testing context."""

    entity_type: ClassVar[str] = "MockEntity"

    name: str

    async def create(self, ctx: SeedContext) -> UUID:
        """Mock entity creation."""
        # Just return a new UUID
        return uuid4()


@dataclass
class FailingEntitySeed(SeedSpec):
    """Seed spec that always fails."""

    entity_type: ClassVar[str] = "FailingEntity"

    name: str

    async def create(self, ctx: SeedContext) -> UUID:
        """Always raise an error."""
        raise ValueError(f"Intentional failure for {self.name}")


@pytest.mark.unit
class TestServiceAccount:
    """Test service account utilities."""

    def test_system_service_account_is_uuid(self):
        """SYSTEM_SERVICE_ACCOUNT is a valid UUID."""
        assert isinstance(SYSTEM_SERVICE_ACCOUNT, UUID)
        assert str(SYSTEM_SERVICE_ACCOUNT) == "00000000-0000-0000-0000-000000000001"

    def test_is_service_account(self):
        """is_service_account checks for system service account."""
        assert is_service_account(SYSTEM_SERVICE_ACCOUNT)
        assert not is_service_account(uuid4())


@pytest.mark.unit
@pytest.mark.asyncio
class TestSeedContextUserContext:
    """Test that SeedContext properly sets pattern user context for events."""

    async def test_context_sets_user_id(self, db: AsyncSession):
        """SeedContext sets the pattern user context on entry."""
        from pattern_stack.atoms.patterns.context import get_current_user_id

        # Before entering context, user_id should be None
        assert get_current_user_id() is None

        async with SeedContext(db) as ctx:
            # Inside context, user_id should be set to service account
            assert get_current_user_id() == SYSTEM_SERVICE_ACCOUNT
            assert get_current_user_id() == ctx.user_id

        # After exiting context, user_id should be cleared
        assert get_current_user_id() is None

    async def test_context_sets_custom_user_id(self, db: AsyncSession):
        """SeedContext sets custom user_id in pattern context."""
        from pattern_stack.atoms.patterns.context import get_current_user_id

        custom_user = uuid4()

        async with SeedContext(db, user_id=custom_user) as ctx:
            assert get_current_user_id() == custom_user
            assert get_current_user_id() == ctx.user_id

        # After exiting, should be cleared
        assert get_current_user_id() is None

    async def test_context_clears_on_error(self, db: AsyncSession):
        """SeedContext clears user context even on error."""
        from pattern_stack.atoms.patterns.context import get_current_user_id

        with pytest.raises(ValueError):
            async with SeedContext(db) as ctx:
                # Verify it's set
                assert get_current_user_id() == SYSTEM_SERVICE_ACCOUNT
                # Raise an error
                raise ValueError("Test error")

        # Should still be cleared after error
        assert get_current_user_id() is None


@pytest.mark.unit
@pytest.mark.asyncio
class TestSeedContext:
    """Test SeedContext functionality."""

    async def test_register_and_resolve_ref(self, db: AsyncSession):
        """Register and resolve references."""
        async with SeedContext(db) as ctx:
            entity_id = uuid4()
            ctx.register_ref("test:entity", entity_id)

            # Resolve should return the UUID
            resolved = ctx.resolve("test:entity")
            assert resolved == entity_id

    async def test_resolve_missing_raises(self, db: AsyncSession):
        """Resolving missing reference raises KeyError."""
        async with SeedContext(db) as ctx:
            with pytest.raises(KeyError) as exc_info:
                ctx.resolve("nonexistent:ref")

            assert "not found" in str(exc_info.value)
            assert "nonexistent:ref" in str(exc_info.value)

    async def test_try_resolve_returns_none(self, db: AsyncSession):
        """try_resolve returns None for missing references."""
        async with SeedContext(db) as ctx:
            result = ctx.try_resolve("nonexistent:ref")
            assert result is None

            # But works for existing refs
            entity_id = uuid4()
            ctx.register_ref("test:exists", entity_id)
            result = ctx.try_resolve("test:exists")
            assert result == entity_id

    async def test_context_commits_on_success(self, db: AsyncSession):
        """Context commits changes on successful exit."""
        seed_key = f"test:commit-{uuid4().hex[:8]}"

        async with SeedContext(db) as ctx:
            spec = MockEntitySeed(seed_key=seed_key, name="Test")
            await spec.resolve(ctx)

        # After context exit, changes should be committed
        # Verify by checking registry in a new query
        result = await SeedRegistry.lookup(db, seed_key)
        assert result is not None

    async def test_context_rollback_on_error(self, db: AsyncSession):
        """Context rolls back changes on error."""
        seed_key = f"test:rollback-{uuid4().hex[:8]}"

        with pytest.raises(ValueError, match="Intentional failure"):
            async with SeedContext(db) as ctx:
                # First create a successful entity
                good_spec = MockEntitySeed(seed_key=seed_key, name="Good")
                await good_spec.resolve(ctx)

                # Then create a failing entity
                bad_spec = FailingEntitySeed(seed_key="test:bad", name="Bad")
                await bad_spec.resolve(ctx)

        # The good entity should have been rolled back too
        result = await SeedRegistry.lookup(db, seed_key)
        assert result is None

    async def test_dry_run_rollback(self, db: AsyncSession):
        """Dry-run mode rolls back all changes."""
        seed_key = f"test:dryrun-{uuid4().hex[:8]}"

        async with SeedContext(db, dry_run=True) as ctx:
            spec = MockEntitySeed(seed_key=seed_key, name="Dry Run")
            entity_id = await spec.resolve(ctx)

            # Inside the context, refs should work
            assert ctx.resolve(seed_key) == entity_id

        # After dry-run exit, nothing should be committed
        result = await SeedRegistry.lookup(db, seed_key)
        assert result is None

    async def test_load_existing_refs(self, db: AsyncSession):
        """Load existing registry entries into refs."""
        # Pre-seed some entities
        seed_keys = []
        entity_ids = []
        for i in range(3):
            seed_key = f"test:existing-{i}-{uuid4().hex[:8]}"
            entity_id = uuid4()
            await SeedRegistry.register(
                db,
                seed_key=seed_key,
                entity_type="MockEntity",
                entity_id=entity_id,
            )
            seed_keys.append(seed_key)
            entity_ids.append(entity_id)

        await db.commit()

        # Create new context and load refs
        async with SeedContext(db) as ctx:
            count = await ctx.load_existing_refs()
            assert count >= 3  # At least our 3 entries

            # All our keys should be resolvable
            for seed_key, entity_id in zip(seed_keys, entity_ids):
                assert ctx.resolve(seed_key) == entity_id

    async def test_record_created(self, db: AsyncSession):
        """record_created increments counter and registers ref."""
        async with SeedContext(db) as ctx:
            entity_id = uuid4()
            ctx.record_created("test:created", entity_id)

            assert ctx._created == 1
            assert ctx.resolve("test:created") == entity_id

    async def test_record_skipped(self, db: AsyncSession):
        """record_skipped increments counter."""
        async with SeedContext(db) as ctx:
            ctx.record_skipped("test:skipped")
            assert ctx._skipped == 1

    async def test_record_error(self, db: AsyncSession):
        """record_error adds to error list."""
        async with SeedContext(db) as ctx:
            ctx.record_error("test:error", "Something went wrong")
            assert len(ctx._errors) == 1
            assert "test:error" in ctx._errors[0]
            assert "Something went wrong" in ctx._errors[0]

    async def test_summary(self, db: AsyncSession):
        """Summary provides human-readable stats."""
        async with SeedContext(db) as ctx:
            ctx.record_created("test:1", uuid4())
            ctx.record_created("test:2", uuid4())
            ctx.record_skipped("test:3")
            ctx.record_error("test:4", "Error")

            summary = ctx.summary
            assert "Created: 2" in summary
            assert "Skipped: 1" in summary
            assert "Errors: 1" in summary

    async def test_summary_dry_run(self, db: AsyncSession):
        """Summary indicates dry-run mode."""
        async with SeedContext(db, dry_run=True) as ctx:
            ctx.record_created("test:1", uuid4())
            summary = ctx.summary
            assert "(dry-run)" in summary

    async def test_context_with_custom_user_id(self, db: AsyncSession):
        """Context can use custom user_id."""
        custom_user = uuid4()
        async with SeedContext(db, user_id=custom_user) as ctx:
            assert ctx.user_id == custom_user

    async def test_context_default_user_id(self, db: AsyncSession):
        """Context defaults to service account."""
        async with SeedContext(db) as ctx:
            assert ctx.user_id == SYSTEM_SERVICE_ACCOUNT

    async def test_context_with_source_file(self, db: AsyncSession):
        """Context tracks source_file."""
        async with SeedContext(db, source_file="test/seeds/demo.yaml") as ctx:
            assert ctx.source_file == "test/seeds/demo.yaml"

    async def test_seed_plan_execution_in_context(self, db: AsyncSession):
        """Execute a SeedPlan within context."""
        plan = SeedPlan()
        plan.add(MockEntitySeed(seed_key="test:plan1", name="Plan 1"))
        plan.add(MockEntitySeed(seed_key="test:plan2", name="Plan 2"))

        async with SeedContext(db) as ctx:
            await plan.execute(ctx)

            # Both should be in refs
            assert "test:plan1" in ctx.refs
            assert "test:plan2" in ctx.refs

            assert ctx._created == 2
