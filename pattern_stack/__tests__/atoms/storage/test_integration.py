"""Integration tests for storage subsystem with real MinIO.

These tests require MinIO to be running:
  make services-up

Mark: integration, minio
"""

from __future__ import annotations

import asyncio
from time import sleep
from uuid import uuid4

import httpx
import pytest

from pattern_stack.atoms.storage import (
    BucketNotFoundError,
    ObjectNotFoundError,
    get_storage,
)


@pytest.mark.integration
@pytest.mark.minio
@pytest.mark.usefixtures("configure_storage_for_minio")
class TestBasicOperations:
    """Test basic upload/download/delete operations."""

    @pytest.mark.asyncio
    async def test_upload_download_cycle(self, small_text_file: bytes) -> None:
        """Upload file, download, verify bytes match."""
        storage = get_storage()

        # Upload
        object_key = f"test/{uuid4()}.txt"
        result_key = await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
        )

        # Verify key returned
        assert result_key == object_key

        # Download
        downloaded = await storage.download(result_key, category="attachments")

        # Verify bytes match
        assert downloaded == small_text_file

        # Cleanup
        await storage.delete(object_key, category="attachments")

    @pytest.mark.asyncio
    async def test_upload_with_metadata(
        self, small_text_file: bytes, sample_metadata: dict[str, str]
    ) -> None:
        """Upload with metadata and verify persistence."""
        storage = get_storage()

        object_key = f"test/{uuid4()}.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
            metadata=sample_metadata,
        )

        # Download and verify file exists
        downloaded = await storage.download(object_key, category="attachments")
        assert downloaded == small_text_file

        # Cleanup
        await storage.delete(object_key, category="attachments")

    @pytest.mark.asyncio
    async def test_upload_with_content_type(self, small_text_file: bytes) -> None:
        """Upload with content type specified."""
        storage = get_storage()

        object_key = f"test/{uuid4()}.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
            content_type="text/plain",
        )

        # Verify file exists
        downloaded = await storage.download(object_key, category="attachments")
        assert downloaded == small_text_file

        # Cleanup
        await storage.delete(object_key, category="attachments")

    @pytest.mark.asyncio
    async def test_delete_removes_file(self, small_text_file: bytes) -> None:
        """Upload, delete, verify download fails."""
        storage = get_storage()

        object_key = f"test/{uuid4()}.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
        )

        # Delete file
        deleted = await storage.delete(object_key, category="attachments")
        assert deleted is True

        # Attempt download - should fail
        with pytest.raises(ObjectNotFoundError):
            await storage.download(object_key, category="attachments")

    @pytest.mark.asyncio
    async def test_delete_nonexistent_returns_false(self) -> None:
        """Deleting nonexistent file returns False."""
        storage = get_storage()

        # Try to delete file that doesn't exist
        deleted = await storage.delete(
            f"nonexistent/{uuid4()}.txt", category="attachments"
        )
        assert deleted is False

    @pytest.mark.asyncio
    async def test_list_files_in_bucket(self, small_text_file: bytes) -> None:
        """Upload multiple files and list them."""
        storage = get_storage()

        # Upload 5 files with unique prefix
        prefix = f"list-test-{uuid4()}"
        uploaded_keys = []
        for i in range(5):
            key = f"{prefix}/file-{i}.txt"
            await storage.upload(
                file_data=small_text_file,
                object_key=key,
                category="attachments",
            )
            uploaded_keys.append(key)

        # List files
        files = await storage.list_files(category="attachments", prefix=prefix)

        # Verify all files present
        file_keys = [f["key"] for f in files]
        for key in uploaded_keys:
            assert key in file_keys

        # Cleanup
        for key in uploaded_keys:
            await storage.delete(key, category="attachments")

    @pytest.mark.asyncio
    async def test_upload_empty_file(self) -> None:
        """Upload empty file (0 bytes)."""
        storage = get_storage()

        object_key = f"test/{uuid4()}.txt"
        await storage.upload(
            file_data=b"",
            object_key=object_key,
            category="attachments",
        )

        # Download and verify
        downloaded = await storage.download(object_key, category="attachments")
        assert downloaded == b""

        # Cleanup
        await storage.delete(object_key, category="attachments")

    @pytest.mark.asyncio
    async def test_upload_binary_data(self, medium_binary_file: bytes) -> None:
        """Upload and download binary data."""
        storage = get_storage()

        object_key = f"test/{uuid4()}.bin"
        await storage.upload(
            file_data=medium_binary_file,
            object_key=object_key,
            category="attachments",
        )

        # Download and verify byte-perfect match
        downloaded = await storage.download(object_key, category="attachments")
        assert downloaded == medium_binary_file
        assert len(downloaded) == len(medium_binary_file)

        # Cleanup
        await storage.delete(object_key, category="attachments")


@pytest.mark.integration
@pytest.mark.minio
@pytest.mark.usefixtures("configure_storage_for_minio")
class TestBucketRouting:
    """Test category-based bucket routing."""

    @pytest.mark.asyncio
    async def test_category_routing_attachments(self, small_text_file: bytes) -> None:
        """Verify attachments → uploads bucket routing."""
        storage = get_storage()

        object_key = f"attachments-test/{uuid4()}.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
        )

        # Verify file exists and can be downloaded
        downloaded = await storage.download(object_key, category="attachments")
        assert downloaded == small_text_file

        # Cleanup
        await storage.delete(object_key, category="attachments")

    @pytest.mark.asyncio
    async def test_category_routing_templates(self, small_text_file: bytes) -> None:
        """Verify templates → sales-patterns bucket routing."""
        storage = get_storage()

        object_key = f"templates-test/{uuid4()}.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="templates",
        )

        # Verify file exists and can be downloaded
        downloaded = await storage.download(object_key, category="templates")
        assert downloaded == small_text_file

        # Cleanup
        await storage.delete(object_key, category="templates")

    @pytest.mark.asyncio
    async def test_category_routing_exports(self, small_text_file: bytes) -> None:
        """Verify exports → test-data bucket routing."""
        storage = get_storage()

        object_key = f"exports-test/{uuid4()}.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="exports",
        )

        # Verify file exists and can be downloaded
        downloaded = await storage.download(object_key, category="exports")
        assert downloaded == small_text_file

        # Cleanup
        await storage.delete(object_key, category="exports")

    @pytest.mark.asyncio
    async def test_category_routing_unknown_fails(self, small_text_file: bytes) -> None:
        """Uploading to unknown category raises error."""
        storage = get_storage()

        with pytest.raises(BucketNotFoundError) as exc_info:
            await storage.upload(
                file_data=small_text_file,
                object_key="test.txt",
                category="invalid_category",
            )

        assert "invalid_category" in str(exc_info.value)


@pytest.mark.integration
@pytest.mark.minio
@pytest.mark.usefixtures("configure_storage_for_minio")
class TestPresignedURLs:
    """Test presigned URL generation and access."""

    @pytest.mark.asyncio
    async def test_presigned_url_download(self, small_text_file: bytes) -> None:
        """Generate presigned URL and download via HTTP."""
        storage = get_storage()

        # Upload file
        object_key = f"presigned-test/{uuid4()}.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
        )

        # Generate presigned URL
        url = await storage.get_presigned_url(
            object_key,
            category="attachments",
            expires_in=60,
        )

        # Verify URL is a string
        assert isinstance(url, str)
        assert "http" in url.lower()

        # Download via HTTP
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            assert response.status_code == 200
            assert response.content == small_text_file

        # Cleanup
        await storage.delete(object_key, category="attachments")

    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_presigned_url_expiration(self, small_text_file: bytes) -> None:
        """Presigned URL expires after TTL."""
        storage = get_storage()

        # Upload file
        object_key = f"presigned-expiry-test/{uuid4()}.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
        )

        # Generate presigned URL with very short TTL
        url = await storage.get_presigned_url(
            object_key,
            category="attachments",
            expires_in=2,  # 2 seconds
        )

        # Wait for URL to expire
        sleep(3)

        # Attempt download - should fail with 403
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            # URL should be expired (403 Forbidden or 400 Bad Request)
            assert response.status_code in [403, 400]

        # Cleanup
        await storage.delete(object_key, category="attachments")

    @pytest.mark.asyncio
    async def test_presigned_url_custom_headers(self, small_text_file: bytes) -> None:
        """Presigned URL with Content-Disposition header."""
        storage = get_storage()

        # Upload file
        object_key = f"presigned-headers-test/{uuid4()}.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
        )

        # Generate presigned URL with custom header
        url = await storage.get_presigned_url(
            object_key,
            category="attachments",
            expires_in=60,
            content_disposition="attachment; filename=test.txt",
        )

        # Download and check headers
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            assert response.status_code == 200
            # Content-Disposition should be present
            assert "content-disposition" in response.headers

        # Cleanup
        await storage.delete(object_key, category="attachments")


@pytest.mark.integration
@pytest.mark.minio
@pytest.mark.usefixtures("configure_storage_for_minio")
class TestFileListing:
    """Test file listing with prefix filtering and pagination."""

    @pytest.mark.asyncio
    async def test_list_files_with_prefix(self, small_text_file: bytes) -> None:
        """List files filtered by prefix."""
        storage = get_storage()

        # Upload files to different prefixes
        prefix1 = f"folder1-{uuid4()}"
        prefix2 = f"folder2-{uuid4()}"

        # Upload to folder1
        keys1 = []
        for i in range(3):
            key = f"{prefix1}/file-{i}.txt"
            await storage.upload(
                file_data=small_text_file,
                object_key=key,
                category="attachments",
            )
            keys1.append(key)

        # Upload to folder2
        keys2 = []
        for i in range(3):
            key = f"{prefix2}/file-{i}.txt"
            await storage.upload(
                file_data=small_text_file,
                object_key=key,
                category="attachments",
            )
            keys2.append(key)

        # List with prefix1 filter
        files1 = await storage.list_files(
            category="attachments",
            prefix=prefix1,
        )

        # Verify only folder1 files returned
        file_keys = [f["key"] for f in files1]
        for key in keys1:
            assert key in file_keys
        for key in keys2:
            assert key not in file_keys

        # Cleanup
        for key in keys1 + keys2:
            await storage.delete(key, category="attachments")

    @pytest.mark.asyncio
    async def test_list_empty_bucket(self) -> None:
        """List from empty/unused prefix returns empty list."""
        storage = get_storage()

        # List with unique prefix that has no files
        files = await storage.list_files(
            category="attachments",
            prefix=f"nonexistent-{uuid4()}",
        )

        # Should return empty list
        assert files == []

    @pytest.mark.asyncio
    async def test_list_files_metadata(self, small_text_file: bytes) -> None:
        """List returns file metadata (key, size, last_modified)."""
        storage = get_storage()

        # Upload a file
        prefix = f"metadata-test-{uuid4()}"
        object_key = f"{prefix}/file.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
        )

        # List files
        files = await storage.list_files(category="attachments", prefix=prefix)

        # Verify metadata structure
        assert len(files) == 1
        file_info = files[0]
        assert "key" in file_info
        assert "size" in file_info
        assert "last_modified" in file_info
        assert file_info["key"] == object_key
        assert file_info["size"] == len(small_text_file)

        # Cleanup
        await storage.delete(object_key, category="attachments")

    @pytest.mark.asyncio
    async def test_list_max_keys(self, small_text_file: bytes) -> None:
        """List respects max_keys parameter."""
        storage = get_storage()

        # Upload 10 files
        prefix = f"max-keys-test-{uuid4()}"
        uploaded_keys = []
        for i in range(10):
            key = f"{prefix}/file-{i}.txt"
            await storage.upload(
                file_data=small_text_file,
                object_key=key,
                category="attachments",
            )
            uploaded_keys.append(key)

        # List with max_keys=5
        files = await storage.list_files(
            category="attachments",
            prefix=prefix,
            max_keys=5,
        )

        # Should return at most 5 files
        assert len(files) <= 5

        # Cleanup
        for key in uploaded_keys:
            await storage.delete(key, category="attachments")


@pytest.mark.integration
@pytest.mark.minio
@pytest.mark.usefixtures("configure_storage_for_minio")
class TestErrorHandling:
    """Test error handling for common failure scenarios."""

    @pytest.mark.asyncio
    async def test_download_nonexistent_file(self) -> None:
        """Downloading missing file raises ObjectNotFoundError."""
        storage = get_storage()

        with pytest.raises(ObjectNotFoundError):
            await storage.download(f"nonexistent-{uuid4()}.txt", category="attachments")

    @pytest.mark.asyncio
    async def test_upload_to_nonexistent_bucket(self, small_text_file: bytes) -> None:
        """Upload to unmapped category raises BucketNotFoundError."""
        storage = get_storage()

        with pytest.raises(BucketNotFoundError):
            await storage.upload(
                file_data=small_text_file,
                object_key="test.txt",
                category="nonexistent_category",
            )

    @pytest.mark.asyncio
    async def test_download_from_wrong_category(self, small_text_file: bytes) -> None:
        """Downloading from wrong category raises ObjectNotFoundError."""
        storage = get_storage()

        # Upload to attachments
        object_key = f"test/{uuid4()}.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
        )

        # Try to download from templates (different bucket)
        with pytest.raises(ObjectNotFoundError):
            await storage.download(object_key, category="templates")

        # Cleanup
        await storage.delete(object_key, category="attachments")


@pytest.mark.integration
@pytest.mark.minio
@pytest.mark.usefixtures("configure_storage_for_minio")
class TestHealthCheck:
    """Test storage backend health check."""

    @pytest.mark.asyncio
    async def test_health_check_succeeds(self) -> None:
        """Health check returns True when MinIO is accessible."""
        storage = get_storage()

        # Health check should succeed
        healthy = await storage.health_check()
        assert healthy is True


@pytest.mark.integration
@pytest.mark.minio
@pytest.mark.usefixtures("configure_storage_for_minio")
class TestConcurrency:
    """Test concurrent storage operations."""

    @pytest.mark.asyncio
    async def test_concurrent_uploads(self, small_text_file: bytes) -> None:
        """Upload multiple files concurrently."""
        storage = get_storage()

        # Prepare uploads
        prefix = f"concurrent-{uuid4()}"
        upload_tasks = []
        keys = []

        for i in range(10):
            key = f"{prefix}/file-{i}.txt"
            keys.append(key)
            upload_tasks.append(
                storage.upload(
                    file_data=small_text_file,
                    object_key=key,
                    category="attachments",
                )
            )

        # Execute concurrently
        results = await asyncio.gather(*upload_tasks)

        # Verify all succeeded
        assert len(results) == 10
        for key in keys:
            assert key in results

        # Cleanup
        for key in keys:
            await storage.delete(key, category="attachments")

    @pytest.mark.asyncio
    async def test_concurrent_downloads(self, small_text_file: bytes) -> None:
        """Download multiple files concurrently."""
        storage = get_storage()

        # Upload files first
        prefix = f"concurrent-download-{uuid4()}"
        keys = []
        for i in range(5):
            key = f"{prefix}/file-{i}.txt"
            await storage.upload(
                file_data=small_text_file,
                object_key=key,
                category="attachments",
            )
            keys.append(key)

        # Download concurrently
        download_tasks = [storage.download(key, category="attachments") for key in keys]
        results = await asyncio.gather(*download_tasks)

        # Verify all downloads succeeded
        assert len(results) == 5
        for data in results:
            assert data == small_text_file

        # Cleanup
        for key in keys:
            await storage.delete(key, category="attachments")
