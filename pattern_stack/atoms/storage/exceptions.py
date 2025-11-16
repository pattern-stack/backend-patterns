"""Exceptions for storage subsystem."""

from __future__ import annotations


class StorageError(Exception):
    """Base exception for storage operations."""


class BucketNotFoundError(StorageError):
    """Raised when a bucket doesn't exist or category has no bucket mapping."""


class ObjectNotFoundError(StorageError):
    """Raised when an object doesn't exist in storage."""


class StorageConnectionError(StorageError):
    """Raised when unable to connect to storage backend."""


class StorageConfigurationError(StorageError):
    """Raised when storage is misconfigured."""
