"""Bucket routing and S3 key generation for storage subsystem.

Provides category-based bucket resolution and key generation with:
- Category to bucket mapping via STORAGE_BUCKET_MAPPINGS
- S3 key generation with optional UUID for uniqueness
- Filename sanitization for S3 compatibility
- Filename length validation (S3 max key length is 1024 bytes)
"""

from __future__ import annotations

import re
import uuid

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)

# S3 has a maximum key length of 1024 bytes
# We use a conservative limit to account for category prefix and UUID
MAX_FILENAME_LENGTH = 255

# Pre-compile regex patterns for better performance
_UNSAFE_CHARS_PATTERN = re.compile(r"[^a-zA-Z0-9._-]")
_MULTIPLE_UNDERSCORES_PATTERN = re.compile(r"_{2,}")
_MULTIPLE_DOTS_PATTERN = re.compile(r"\.{2,}")


class BucketRouter:
    """Handles category-based bucket routing for storage operations."""

    @staticmethod
    def resolve_bucket(category: str) -> str:
        """Resolve bucket name from category.

        Args:
            category: Storage category (e.g., "attachments", "templates")

        Returns:
            str: Bucket name for the category

        Raises:
            ValueError: If category is not in STORAGE_BUCKET_MAPPINGS
        """
        settings = get_settings()
        mappings: dict[str, str] = getattr(settings, "STORAGE_BUCKET_MAPPINGS", {})

        if category not in mappings:
            raise ValueError(
                f"Unknown storage category: {category}. "
                f"Valid categories: {list(mappings.keys())}"
            )

        bucket = mappings[category]
        logger.debug(f"Resolved category '{category}' to bucket '{bucket}'")
        return bucket

    @staticmethod
    def generate_key(category: str, filename: str, unique: bool = True) -> str:
        """Generate S3 key with category prefix and optional UUID.

        Args:
            category: Storage category for prefix
            filename: Original filename (will be sanitized)
            unique: If True, include UUID in path for uniqueness

        Returns:
            str: S3 key in format:
                - "{category}/{uuid}/{filename}" if unique=True
                - "{category}/{filename}" if unique=False
        """
        sanitized = BucketRouter._sanitize_filename(filename)

        if unique:
            unique_id = str(uuid.uuid4())
            key = f"{category}/{unique_id}/{sanitized}"
        else:
            key = f"{category}/{sanitized}"

        logger.debug(f"Generated key: {key}")
        return key

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        """Sanitize filename for S3 compatibility.

        Removes or replaces unsafe characters:
        - Spaces → underscores
        - Special characters → removed or replaced
        - Multiple underscores → single underscore
        - Enforces maximum filename length

        Args:
            filename: Original filename

        Returns:
            str: Sanitized filename safe for S3

        Raises:
            ValueError: If filename exceeds maximum length after sanitization
        """
        # Replace spaces with underscores
        sanitized = filename.replace(" ", "_")

        # Remove unsafe characters (keep alphanumeric, dash, underscore, dot)
        sanitized = _UNSAFE_CHARS_PATTERN.sub("", sanitized)

        # Collapse multiple underscores
        sanitized = _MULTIPLE_UNDERSCORES_PATTERN.sub("_", sanitized)

        # Collapse multiple dots (but preserve single dots for extensions)
        sanitized = _MULTIPLE_DOTS_PATTERN.sub(".", sanitized)

        # Remove leading/trailing underscores or dots
        sanitized = sanitized.strip("_.")

        # Ensure not empty
        if not sanitized:
            sanitized = "file"

        # Check length limit
        if len(sanitized) > MAX_FILENAME_LENGTH:
            # Try to preserve file extension if present
            ext_idx = sanitized.rfind(".")
            if ext_idx > 0 and ext_idx > MAX_FILENAME_LENGTH - 20:
                extension = sanitized[ext_idx:]
                base_limit = MAX_FILENAME_LENGTH - len(extension)
                sanitized = sanitized[:base_limit] + extension
            else:
                sanitized = sanitized[:MAX_FILENAME_LENGTH]
            
            logger.warning(
                f"Filename truncated from {len(filename)} to {len(sanitized)} bytes"
            )

        return sanitized


# Convenience functions for direct usage
def resolve_bucket(category: str) -> str:
    """Convenience function for bucket resolution."""
    return BucketRouter.resolve_bucket(category)


def generate_key(category: str, filename: str, unique: bool = True) -> str:
    """Convenience function for key generation."""
    return BucketRouter.generate_key(category, filename, unique)
