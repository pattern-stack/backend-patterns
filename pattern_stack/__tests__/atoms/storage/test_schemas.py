"""Tests for storage subsystem schemas."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from pattern_stack.atoms.storage.schemas import (
    BucketConfig,
    FileMetadata,
    UploadResult,
)


class TestUploadResult:
    """Test UploadResult schema."""

    def test_valid_upload_result(self):
        """Test creating valid UploadResult."""
        result = UploadResult(
            bucket="test-bucket",
            key="path/to/file.txt",
            url="https://example.com/file.txt",
            size=1024,
            content_type="text/plain",
            metadata={"user_id": "123"},
        )

        assert result.bucket == "test-bucket"
        assert result.key == "path/to/file.txt"
        assert result.url == "https://example.com/file.txt"
        assert result.size == 1024
        assert result.content_type == "text/plain"
        assert result.metadata == {"user_id": "123"}

    def test_upload_result_with_defaults(self):
        """Test UploadResult with default metadata."""
        result = UploadResult(
            bucket="bucket",
            key="key",
            url="https://example.com/file",
            size=100,
            content_type="application/octet-stream",
        )

        assert result.metadata == {}

    def test_upload_result_empty_bucket(self):
        """Test that empty bucket raises validation error."""
        with pytest.raises(ValidationError, match="Value cannot be empty"):
            UploadResult(
                bucket="",
                key="key",
                url="https://example.com/file",
                size=100,
                content_type="text/plain",
            )

    def test_upload_result_empty_key(self):
        """Test that empty key raises validation error."""
        with pytest.raises(ValidationError, match="Value cannot be empty"):
            UploadResult(
                bucket="bucket",
                key="   ",
                url="https://example.com/file",
                size=100,
                content_type="text/plain",
            )

    def test_upload_result_negative_size(self):
        """Test that negative size raises validation error."""
        with pytest.raises(ValidationError):
            UploadResult(
                bucket="bucket",
                key="key",
                url="https://example.com/file",
                size=-1,
                content_type="text/plain",
            )

    def test_upload_result_invalid_url(self):
        """Test that invalid URL raises validation error."""
        with pytest.raises(
            ValidationError, match="URL must start with http://, https://, or s3://"
        ):
            UploadResult(
                bucket="bucket",
                key="key",
                url="ftp://example.com/file",
                size=100,
                content_type="text/plain",
            )

    def test_upload_result_s3_url(self):
        """Test that s3:// URLs are valid."""
        result = UploadResult(
            bucket="bucket",
            key="key",
            url="s3://bucket/key",
            size=100,
            content_type="text/plain",
        )
        assert result.url == "s3://bucket/key"


class TestFileMetadata:
    """Test FileMetadata schema."""

    def test_valid_file_metadata(self):
        """Test creating valid FileMetadata."""
        now = datetime.now(UTC)
        metadata = FileMetadata(
            bucket="test-bucket",
            key="file.txt",
            size=2048,
            content_type="text/plain",
            last_modified=now,
            etag="abc123",
        )

        assert metadata.bucket == "test-bucket"
        assert metadata.key == "file.txt"
        assert metadata.size == 2048
        assert metadata.content_type == "text/plain"
        assert metadata.last_modified == now
        assert metadata.etag == "abc123"

    def test_file_metadata_without_etag(self):
        """Test FileMetadata with no etag."""
        metadata = FileMetadata(
            bucket="bucket",
            key="key",
            size=100,
            content_type="text/plain",
            last_modified=datetime.now(UTC),
        )

        assert metadata.etag is None

    def test_file_metadata_empty_bucket(self):
        """Test that empty bucket raises validation error."""
        with pytest.raises(ValidationError, match="Value cannot be empty"):
            FileMetadata(
                bucket="",
                key="key",
                size=100,
                content_type="text/plain",
                last_modified=datetime.now(UTC),
            )


class TestBucketConfig:
    """Test BucketConfig schema."""

    def test_valid_bucket_config(self):
        """Test creating valid BucketConfig."""
        config = BucketConfig(
            name="my-bucket",
            category_prefixes={"attachments": "uploads/", "templates": "templates/"},
            region="us-west-2",
            storage_class="STANDARD_IA",
        )

        assert config.name == "my-bucket"
        assert config.category_prefixes == {
            "attachments": "uploads/",
            "templates": "templates/",
        }
        assert config.region == "us-west-2"
        assert config.storage_class == "STANDARD_IA"

    def test_bucket_config_defaults(self):
        """Test BucketConfig with default values."""
        config = BucketConfig(name="test-bucket")

        assert config.category_prefixes == {}
        assert config.region == "us-east-1"
        assert config.storage_class == "STANDARD"

    def test_bucket_config_name_validation_length(self):
        """Test bucket name length validation."""
        # Too short
        with pytest.raises(
            ValidationError, match="Bucket name must be between 3 and 63 characters"
        ):
            BucketConfig(name="ab")

        # Too long
        with pytest.raises(
            ValidationError, match="Bucket name must be between 3 and 63 characters"
        ):
            BucketConfig(name="a" * 64)

    def test_bucket_config_name_validation_format(self):
        """Test bucket name format validation."""
        # Must start with alphanumeric
        with pytest.raises(
            ValidationError, match="Bucket name must start and end with alphanumeric"
        ):
            BucketConfig(name="-bucket")

        # Must end with alphanumeric
        with pytest.raises(
            ValidationError, match="Bucket name must start and end with alphanumeric"
        ):
            BucketConfig(name="bucket-")

    def test_bucket_config_name_lowercase(self):
        """Test that bucket name is converted to lowercase."""
        config = BucketConfig(name="MyBucket")
        assert config.name == "mybucket"

    def test_bucket_config_invalid_storage_class(self):
        """Test invalid storage class raises validation error."""
        with pytest.raises(ValidationError, match="Storage class must be one of"):
            BucketConfig(name="bucket", storage_class="INVALID")

    def test_bucket_config_storage_class_case_insensitive(self):
        """Test storage class is case-insensitive."""
        config = BucketConfig(name="bucket", storage_class="glacier")
        assert config.storage_class == "GLACIER"
