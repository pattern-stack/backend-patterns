"""Test scope management for multi-tenant and relationship-based context.

This test suite validates the ScopeRegistry, scope loading, and context management
for request-scoped data like household_ids, org_ids, etc.
"""

import asyncio
import threading
import uuid
from unittest.mock import MagicMock

import pytest

from pattern_stack.atoms.patterns.scope import (
    ScopeRegistry,
    cleanup_session,
    clear_scopes,
    get_all_scopes,
    get_scope,
    initialize_session,
    set_scopes,
)


@pytest.fixture(autouse=True)
def cleanup_registry():
    """Ensure registry and scopes are cleaned up after each test."""
    yield
    ScopeRegistry.clear()
    clear_scopes()


class TestScopeRegistry:
    """Test ScopeRegistry registration and loading."""

    def test_register_scope_loader(self):
        """Registering a scope loader should add it to the registry."""

        @ScopeRegistry.register("test_scope")
        async def load_test(db, user_id):
            return ["value1", "value2"]

        assert "test_scope" in ScopeRegistry.get_registered_scopes()

    def test_register_multiple_scopes(self):
        """Multiple scope loaders can be registered."""

        @ScopeRegistry.register("scope_a")
        async def load_a(db, user_id):
            return ["a"]

        @ScopeRegistry.register("scope_b")
        async def load_b(db, user_id):
            return ["b"]

        registered = ScopeRegistry.get_registered_scopes()
        assert "scope_a" in registered
        assert "scope_b" in registered

    def test_reregister_scope_overwrites(self, caplog):
        """Re-registering a scope should overwrite and warn."""

        @ScopeRegistry.register("duplicate_scope")
        async def load_first(db, user_id):
            return "first"

        @ScopeRegistry.register("duplicate_scope")
        async def load_second(db, user_id):
            return "second"

        # Should have warning in logs
        assert any("re-registered" in r.message for r in caplog.records)

    def test_clear_removes_all_loaders(self):
        """Clear should remove all registered loaders."""

        @ScopeRegistry.register("to_clear")
        async def load_clear(db, user_id):
            return "cleared"

        assert len(ScopeRegistry.get_registered_scopes()) > 0
        ScopeRegistry.clear()
        assert len(ScopeRegistry.get_registered_scopes()) == 0

    @pytest.mark.asyncio
    async def test_load_all_calls_loaders(self):
        """load_all should call all registered loaders."""
        user_id = uuid.uuid4()
        mock_db = MagicMock()

        @ScopeRegistry.register("households")
        async def load_households(db, uid):
            return [uuid.uuid4(), uuid.uuid4()]

        @ScopeRegistry.register("orgs")
        async def load_orgs(db, uid):
            return [uuid.uuid4()]

        scopes = await ScopeRegistry.load_all(mock_db, user_id)

        assert "households" in scopes
        assert "orgs" in scopes
        assert len(scopes["households"]) == 2
        assert len(scopes["orgs"]) == 1

    @pytest.mark.asyncio
    async def test_load_all_handles_failure_gracefully(self, caplog):
        """Loader failures should not break other loaders."""
        user_id = uuid.uuid4()
        mock_db = MagicMock()

        @ScopeRegistry.register("working")
        async def load_working(db, uid):
            return ["works"]

        @ScopeRegistry.register("failing")
        async def load_failing(db, uid):
            raise ValueError("Test failure")

        scopes = await ScopeRegistry.load_all(mock_db, user_id)

        # Working scope should still load
        assert scopes["working"] == ["works"]
        # Failing scope should be None
        assert scopes["failing"] is None
        # Error should be logged
        assert any(
            "Failed to load scope 'failing'" in r.message for r in caplog.records
        )

    @pytest.mark.asyncio
    async def test_load_all_strict_mode_raises(self):
        """strict=True should raise on loader failure."""
        user_id = uuid.uuid4()
        mock_db = MagicMock()

        @ScopeRegistry.register("failing_strict")
        async def load_failing(db, uid):
            raise ValueError("Strict mode test")

        with pytest.raises(RuntimeError, match="failed to load"):
            await ScopeRegistry.load_all(mock_db, user_id, strict=True)

    @pytest.mark.asyncio
    async def test_get_failed_scopes_tracks_failures(self):
        """get_failed_scopes should return names of failed loaders."""
        user_id = uuid.uuid4()
        mock_db = MagicMock()

        @ScopeRegistry.register("ok_scope")
        async def load_ok(db, uid):
            return "ok"

        @ScopeRegistry.register("bad_scope")
        async def load_bad(db, uid):
            raise Exception("bad")

        await ScopeRegistry.load_all(mock_db, user_id)

        failed = ScopeRegistry.get_failed_scopes()
        assert "bad_scope" in failed
        assert "ok_scope" not in failed

    @pytest.mark.asyncio
    async def test_failed_scopes_cleared_on_new_load(self):
        """Failed scopes should be cleared on each new load_all call."""
        user_id = uuid.uuid4()
        mock_db = MagicMock()

        call_count = 0

        @ScopeRegistry.register("conditional")
        async def load_conditional(db, uid):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise Exception("First call fails")
            return "success"

        # First call - fails
        await ScopeRegistry.load_all(mock_db, user_id)
        assert "conditional" in ScopeRegistry.get_failed_scopes()

        # Second call - succeeds
        await ScopeRegistry.load_all(mock_db, user_id)
        assert "conditional" not in ScopeRegistry.get_failed_scopes()


class TestScopeRegistryThreadSafety:
    """Test thread safety of scope registration."""

    def test_concurrent_registration_is_safe(self):
        """Concurrent registrations should not corrupt the registry."""
        results = []
        errors = []

        def register_scope(n):
            try:

                @ScopeRegistry.register(f"concurrent_{n}")
                async def loader(db, uid):
                    return n

                results.append(n)
            except Exception as e:
                errors.append(e)

        threads = [
            threading.Thread(target=register_scope, args=(i,)) for i in range(10)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # All registrations should succeed
        assert len(errors) == 0
        assert len(results) == 10
        registered = ScopeRegistry.get_registered_scopes()
        for i in range(10):
            assert f"concurrent_{i}" in registered


class TestScopeContextFunctions:
    """Test scope context get/set/clear functions."""

    def test_set_and_get_scopes(self):
        """Setting scopes should make them retrievable."""
        test_scopes = {
            "household_ids": [uuid.uuid4(), uuid.uuid4()],
            "org_id": uuid.uuid4(),
        }

        set_scopes(test_scopes)

        assert get_scope("household_ids") == test_scopes["household_ids"]
        assert get_scope("org_id") == test_scopes["org_id"]

    def test_get_scope_with_default(self):
        """get_scope should return default when scope not found."""
        set_scopes({})

        result = get_scope("nonexistent", [])
        assert result == []

    def test_get_scope_returns_none_when_not_initialized(self):
        """get_scope should return None when scopes not set."""
        clear_scopes()

        result = get_scope("any_scope")
        assert result is None

    def test_get_scope_with_default_when_not_initialized(self):
        """get_scope should return default when scopes not initialized."""
        clear_scopes()

        result = get_scope("any_scope", "default_value")
        assert result == "default_value"

    def test_get_all_scopes_returns_copy(self):
        """get_all_scopes should return a copy to prevent mutation."""
        original = {"test": "value"}
        set_scopes(original)

        result = get_all_scopes()
        result["test"] = "modified"

        # Original should be unchanged
        assert get_scope("test") == "value"

    def test_get_all_scopes_when_not_initialized(self):
        """get_all_scopes should return empty dict when not initialized."""
        clear_scopes()

        result = get_all_scopes()
        assert result == {}

    def test_clear_scopes(self):
        """clear_scopes should remove all scope data."""
        set_scopes({"test": "value"})
        assert get_scope("test") == "value"

        clear_scopes()
        assert get_scope("test") is None


class TestScopeContextIsolation:
    """Test that scopes are properly isolated between async contexts."""

    @pytest.mark.asyncio
    async def test_scopes_isolated_between_tasks(self):
        """Different async tasks should have isolated scope contexts."""
        results = {}

        async def task_with_scope(task_id, scope_value):
            set_scopes({"task_scope": scope_value})
            await asyncio.sleep(0.01)  # Let other tasks run
            results[task_id] = get_scope("task_scope")

        tasks = [
            asyncio.create_task(task_with_scope(1, "value_1")),
            asyncio.create_task(task_with_scope(2, "value_2")),
            asyncio.create_task(task_with_scope(3, "value_3")),
        ]
        await asyncio.gather(*tasks)

        # Each task should see its own scope value
        assert results[1] == "value_1"
        assert results[2] == "value_2"
        assert results[3] == "value_3"


class TestInitializeSession:
    """Test initialize_session integration function."""

    @pytest.mark.asyncio
    async def test_initialize_session_with_user_object(self):
        """initialize_session should work with user object having .id."""
        mock_db = MagicMock()
        user_id = uuid.uuid4()
        mock_user = MagicMock()
        mock_user.id = user_id

        @ScopeRegistry.register("test_init")
        async def load_test(db, uid):
            return [uid]

        await initialize_session(mock_db, mock_user)

        # Scope should be loaded
        assert get_scope("test_init") == [user_id]

    @pytest.mark.asyncio
    async def test_initialize_session_with_user_id_directly(self):
        """initialize_session should work with user_id parameter."""
        mock_db = MagicMock()
        user_id = uuid.uuid4()

        @ScopeRegistry.register("direct_id")
        async def load_direct(db, uid):
            return uid

        await initialize_session(mock_db, user_id=user_id)

        assert get_scope("direct_id") == user_id

    @pytest.mark.asyncio
    async def test_initialize_session_prefers_user_id_param(self):
        """user_id parameter should take precedence over user.id."""
        mock_db = MagicMock()
        user_obj_id = uuid.uuid4()
        explicit_id = uuid.uuid4()

        mock_user = MagicMock()
        mock_user.id = user_obj_id

        loaded_uid = None

        @ScopeRegistry.register("precedence")
        async def load_precedence(db, uid):
            nonlocal loaded_uid
            loaded_uid = uid
            return uid

        await initialize_session(mock_db, mock_user, user_id=explicit_id)

        # Should use explicit user_id
        assert loaded_uid == explicit_id

    @pytest.mark.asyncio
    async def test_initialize_session_without_user_does_nothing(self, caplog):
        """initialize_session should warn and return when no user provided."""
        mock_db = MagicMock()

        await initialize_session(mock_db, None, user_id=None)

        # Should have warning
        assert any("without valid user" in r.message for r in caplog.records)

    @pytest.mark.asyncio
    async def test_initialize_session_strict_mode(self):
        """initialize_session should propagate strict mode to load_all."""
        mock_db = MagicMock()
        user_id = uuid.uuid4()

        @ScopeRegistry.register("strict_test")
        async def load_strict(db, uid):
            raise ValueError("Strict failure")

        with pytest.raises(RuntimeError):
            await initialize_session(mock_db, user_id=user_id, strict=True)


class TestCleanupSession:
    """Test cleanup_session function."""

    @pytest.mark.asyncio
    async def test_cleanup_session_clears_scopes(self):
        """cleanup_session should clear all scope data."""
        from pattern_stack.atoms.patterns.context import (
            get_current_user_id,
            set_current_user_id,
        )

        user_id = uuid.uuid4()
        set_current_user_id(user_id)
        set_scopes({"test": "value"})

        # Verify set
        assert get_current_user_id() == user_id
        assert get_scope("test") == "value"

        cleanup_session()

        # Should be cleared
        assert get_current_user_id() is None
        assert get_scope("test") is None
