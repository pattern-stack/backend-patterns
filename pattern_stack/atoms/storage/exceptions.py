"""Storage subsystem exceptions."""


class StorageError(Exception):
    """Base exception for all storage errors."""


class BucketNotFoundError(StorageError):
    """Raised when S3 bucket does not exist."""

    def __init__(self, bucket: str, message: str | None = None) -> None:
        self.bucket = bucket
        msg = message or f"Bucket '{bucket}' not found"
        super().__init__(msg)


class ObjectNotFoundError(StorageError):
    """Raised when S3 object does not exist."""

    def __init__(self, bucket: str, key: str, message: str | None = None) -> None:
        self.bucket = bucket
        self.key = key
        msg = message or f"Object '{key}' not found in bucket '{bucket}'"
        super().__init__(msg)


class UploadError(StorageError):
    """Raised when file upload fails."""


class DownloadError(StorageError):
    """Raised when file download fails."""


class ConnectionError(StorageError):
    """Raised when connection to S3 fails."""


class PresignedUrlError(StorageError):
    """Raised when presigned URL generation fails."""


class ListFilesError(StorageError):
    """Raised when file listing fails."""


class MetadataError(StorageError):
    """Raised when metadata operation fails."""
