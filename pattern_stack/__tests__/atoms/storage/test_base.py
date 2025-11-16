"""Tests for storage base class."""

from abc import ABC

import pytest

from pattern_stack.atoms.storage.base import StorageBase


class TestStorageBase:
    """Test StorageBase abstract class."""

    def test_is_abstract(self):
        """Test that StorageBase is an abstract class."""
        assert issubclass(StorageBase, ABC)

    def test_cannot_instantiate(self):
        """Test that StorageBase cannot be instantiated directly."""
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            StorageBase()

    def test_has_required_methods(self):
        """Test that StorageBase defines all required abstract methods."""
        required_methods = [
            "upload",
            "download",
            "delete",
            "get_presigned_url",
            "list_files",
        ]

        for method_name in required_methods:
            assert hasattr(StorageBase, method_name)
            method = getattr(StorageBase, method_name)
            assert callable(method)

    def test_has_health_check(self):
        """Test that StorageBase has health_check method."""
        assert hasattr(StorageBase, "health_check")
        assert callable(StorageBase.health_check)

    def test_has_context_manager_methods(self):
        """Test that StorageBase has async context manager methods."""
        assert hasattr(StorageBase, "__aenter__")
        assert hasattr(StorageBase, "__aexit__")


class TestStorageBaseImplementation:
    """Test implementing StorageBase."""

    @pytest.mark.asyncio
    async def test_can_implement_storage_base(self):
        """Test that a concrete class can implement StorageBase."""

        class TestStorage(StorageBase):
            async def upload(self, file, category, filename, metadata=None):
                return {"bucket": "test", "key": "test"}

            async def download(self, bucket, key):
                return b"test"

            async def delete(self, bucket, key):
                return True

            async def get_presigned_url(self, bucket, key, expires_in=3600):
                return "https://example.com/test"

            async def list_files(self, bucket, prefix=""):
                return []

        # Should be able to instantiate
        storage = TestStorage()
        assert isinstance(storage, StorageBase)

        # Should work as context manager
        async with storage as s:
            assert s is storage

    @pytest.mark.asyncio
    async def test_health_check_default(self):
        """Test that default health_check returns True."""

        class TestStorage(StorageBase):
            async def upload(self, file, category, filename, metadata=None):
                return {"bucket": "test", "key": "test"}

            async def download(self, bucket, key):
                return b"test"

            async def delete(self, bucket, key):
                return True

            async def get_presigned_url(self, bucket, key, expires_in=3600):
                return "https://example.com/test"

            async def list_files(self, bucket, prefix=""):
                return []

        storage = TestStorage()
        assert await storage.health_check() is True
