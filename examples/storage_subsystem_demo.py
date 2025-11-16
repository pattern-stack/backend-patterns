"""Storage subsystem demo: shows direct API and convenience function usage.

Run with:
  uv run python examples/storage_subsystem_demo.py

or with MinIO running:
  make services-up
  uv run python examples/storage_subsystem_demo.py

Features demonstrated:
1. Upload file to storage
2. Download file from storage
3. Generate presigned URL
4. List files by category
5. Delete file from storage
6. Error handling (bucket not found, object not found)
"""

from __future__ import annotations

import asyncio

from pattern_stack.atoms.storage import (
    ObjectNotFoundError,
    UploadResult,
    storage_delete,
    storage_download,
    storage_get_url,
    storage_list,
    storage_upload,
)


async def demo_upload() -> None:
    """Demonstrate file upload."""
    print("\n=== Upload Demo ===")

    # Upload a simple file
    file_content = b"Hello, Pattern Stack storage!"
    result: UploadResult = await storage_upload(
        file=file_content,
        category="attachments",
        filename="demo.txt",
        metadata={"author": "demo", "type": "text"},
    )

    print("Uploaded file:")
    print(f"  Bucket: {result.bucket}")
    print(f"  Key: {result.key}")
    print(f"  Size: {result.size} bytes")
    print(f"  Content-Type: {result.content_type}")
    print(f"  URL: {result.url}")


async def demo_download() -> None:
    """Demonstrate file download."""
    print("\n=== Download Demo ===")

    # First upload a file
    file_content = b"Content to download"
    result = await storage_upload(
        file=file_content, category="attachments", filename="download-test.txt"
    )

    # Download it back
    downloaded = await storage_download(result.bucket, result.key)
    print(f"Downloaded {len(downloaded)} bytes")
    print(f"Content: {downloaded.decode()}")


async def demo_presigned_url() -> None:
    """Demonstrate presigned URL generation."""
    print("\n=== Presigned URL Demo ===")

    # Upload file
    result = await storage_upload(
        file=b"Shareable content", category="attachments", filename="share.txt"
    )

    # Generate URL valid for 1 hour
    url = await storage_get_url(result.bucket, result.key, expires_in=3600)
    print("Presigned URL (expires in 1 hour):")
    print(f"  {url}")


async def demo_list_files() -> None:
    """Demonstrate listing files."""
    print("\n=== List Files Demo ===")

    # Upload several files with same prefix
    for i in range(3):
        await storage_upload(
            file=f"File {i}".encode(),
            category="attachments",
            filename=f"demo/file_{i}.txt",
        )

    # List files with prefix
    files = await storage_list("uploads", prefix="attachments/demo/")
    print(f"Found {len(files)} files with prefix 'attachments/demo/':")
    for file in files:
        print(f"  - {file.key} ({file.size} bytes)")


async def demo_delete() -> None:
    """Demonstrate file deletion."""
    print("\n=== Delete Demo ===")

    # Upload file
    result = await storage_upload(
        file=b"Temporary content", category="attachments", filename="temp.txt"
    )
    print(f"Uploaded: {result.key}")

    # Delete it
    deleted = await storage_delete(result.bucket, result.key)
    print(f"Deleted: {deleted}")

    # Try to delete again (should return False)
    deleted_again = await storage_delete(result.bucket, result.key)
    print(f"Delete again: {deleted_again}")


async def demo_error_handling() -> None:
    """Demonstrate error handling."""
    print("\n=== Error Handling Demo ===")

    # Try to download non-existent file
    try:
        await storage_download("uploads", "does-not-exist.txt")
    except ObjectNotFoundError as e:
        print(f"Caught expected error: {e}")


async def main() -> None:
    """Run all demos."""
    print("=== Pattern Stack Storage Subsystem Demo ===")
    print("Note: Using in-memory storage backend")

    try:
        await demo_upload()
        await demo_download()
        await demo_presigned_url()
        await demo_list_files()
        await demo_delete()
        await demo_error_handling()

        print("\n✅ All demos completed successfully!")
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
