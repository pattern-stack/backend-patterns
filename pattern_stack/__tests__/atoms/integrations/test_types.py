"""Tests for integrations types."""

import pytest

from pattern_stack.atoms.integrations.types import SyncStatus


class TestSyncStatus:
    """Tests for SyncStatus enum."""

    def test_sync_status_values(self):
        """SyncStatus has expected values."""
        assert SyncStatus.PENDING.value == "pending"
        assert SyncStatus.SYNCED.value == "synced"
        assert SyncStatus.ERROR.value == "error"

    def test_sync_status_is_string_enum(self):
        """SyncStatus members are strings."""
        assert isinstance(SyncStatus.PENDING, str)
        assert SyncStatus.PENDING == "pending"

    def test_sync_status_membership(self):
        """Can check status membership."""
        assert "pending" in [s.value for s in SyncStatus]
        assert "invalid" not in [s.value for s in SyncStatus]

    def test_sync_status_from_string(self):
        """Can create SyncStatus from string."""
        status = SyncStatus("pending")
        assert status == SyncStatus.PENDING

    def test_sync_status_invalid_raises(self):
        """Invalid status raises ValueError."""
        with pytest.raises(ValueError):
            SyncStatus("invalid")
