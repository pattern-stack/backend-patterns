"""Routing and key generation tests for storage subsystem."""

from __future__ import annotations

import re

import pytest

from pattern_stack.atoms.storage.routing import (
    BucketRouter,
    generate_key,
    resolve_bucket,
)


@pytest.mark.unit
class TestBucketRouting:
    """Test suite for bucket resolution."""

    @pytest.mark.parametrize(
        "category,expected_bucket",
        [
            ("attachments", "uploads"),
            ("templates", "sales-patterns"),
            ("exports", "sales-patterns"),
            ("system", "sales-patterns"),
            ("test", "test-data"),
        ],
    )
    def test_resolve_bucket_valid_categories(
        self, category: str, expected_bucket: str
    ) -> None:
        """Test bucket resolution for valid categories."""
        bucket = resolve_bucket(category)
        assert bucket == expected_bucket

    def test_resolve_bucket_unknown_category_raises_error(self) -> None:
        """Test unknown category raises ValueError."""
        with pytest.raises(ValueError, match="Unknown storage category: invalid"):
            resolve_bucket("invalid")

    def test_resolve_bucket_includes_valid_categories_in_error(self) -> None:
        """Test error message includes valid categories."""
        with pytest.raises(ValueError, match="Valid categories"):
            resolve_bucket("invalid")

    def test_bucket_router_class_method(self) -> None:
        """Test BucketRouter.resolve_bucket class method."""
        bucket = BucketRouter.resolve_bucket("attachments")
        assert bucket == "uploads"


@pytest.mark.unit
class TestKeyGeneration:
    """Test suite for S3 key generation."""

    def test_generate_key_with_unique_includes_uuid(self) -> None:
        """Test unique=True includes UUID in path."""
        key = generate_key("attachments", "document.pdf", unique=True)

        # Format: attachments/{uuid}/document.pdf
        parts = key.split("/")
        assert len(parts) == 3
        assert parts[0] == "attachments"
        assert parts[2] == "document.pdf"

        # Validate UUID format (8-4-4-4-12)
        uuid_pattern = re.compile(
            r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
        )
        assert uuid_pattern.match(parts[1])

    def test_generate_key_without_unique_excludes_uuid(self) -> None:
        """Test unique=False excludes UUID from path."""
        key = generate_key("templates", "template.xlsx", unique=False)

        # Format: templates/template.xlsx
        assert key == "templates/template.xlsx"

    @pytest.mark.parametrize(
        "filename,expected",
        [
            ("document.pdf", "document.pdf"),
            ("my document.pdf", "my_document.pdf"),
            ("file  with   spaces.txt", "file_with_spaces.txt"),
            ("special!@#$%chars.doc", "specialchars.doc"),
            ("file-with-dashes.pdf", "file-with-dashes.pdf"),
            ("file_with_underscores.pdf", "file_with_underscores.pdf"),
            ("UPPERCASE.PDF", "UPPERCASE.PDF"),
            ("", "file"),
            ("___dots...pdf", "dots.pdf"),
            ("file with.multiple.dots.txt", "file_with.multiple.dots.txt"),
        ],
    )
    def test_filename_sanitization(self, filename: str, expected: str) -> None:
        """Test filename sanitization handles various cases."""
        key = generate_key("test", filename, unique=False)
        assert key == f"test/{expected}"

    def test_generate_key_preserves_file_extension(self) -> None:
        """Test file extensions are preserved after sanitization."""
        key = generate_key("test", "my file.PDF", unique=False)
        assert key.endswith(".PDF")

    def test_generate_key_different_categories(self) -> None:
        """Test key generation works for different categories."""
        key1 = generate_key("attachments", "file.pdf", unique=False)
        key2 = generate_key("templates", "file.pdf", unique=False)

        assert key1 == "attachments/file.pdf"
        assert key2 == "templates/file.pdf"

    def test_generate_key_unique_true_is_default(self) -> None:
        """Test unique=True is the default behavior."""
        key = generate_key("test", "file.pdf")

        # Should have UUID in middle
        parts = key.split("/")
        assert len(parts) == 3

    def test_sanitize_filename_removes_unsafe_characters(self) -> None:
        """Test filename sanitization removes unsafe characters."""
        key = generate_key("test", "file@#$%.txt", unique=False)
        # Should remove @#$% characters
        assert "@" not in key
        assert "#" not in key
        assert "$" not in key
        assert "%" not in key

    def test_sanitize_filename_collapses_multiple_underscores(self) -> None:
        """Test multiple underscores are collapsed to single."""
        key = generate_key("test", "file___name.txt", unique=False)
        assert key == "test/file_name.txt"

    def test_sanitize_filename_removes_leading_trailing_chars(self) -> None:
        """Test leading/trailing underscores and dots are removed."""
        key = generate_key("test", "___file.txt___", unique=False)
        assert key == "test/file.txt"

    def test_bucket_router_generate_key(self) -> None:
        """Test BucketRouter.generate_key class method."""
        key = BucketRouter.generate_key("test", "file.pdf", unique=False)
        assert key == "test/file.pdf"

    def test_generate_key_logs_debug_message(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Test key generation logs debug message."""
        import logging

        caplog.set_level(logging.DEBUG)
        generate_key("test", "file.pdf", unique=False)

        assert any("Generated key" in record.message for record in caplog.records)
