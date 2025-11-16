"""Exception hierarchy for storage subsystem.

Defines storage-specific exceptions for error handling.
"""

from __future__ import annotations


class StorageError(Exception):
    """Base exception for storage operations."""



class BucketNotFoundError(StorageError):
    """Raised when a bucket doesn't exist."""



class ObjectNotFoundError(StorageError):
    """Raised when an object doesn't exist."""



class UploadError(StorageError):
    """Raised when file upload fails."""



class DownloadError(StorageError):
    """Raised when file download fails."""



class ConnectionError(StorageError):
    """Raised when connection to storage backend fails."""

