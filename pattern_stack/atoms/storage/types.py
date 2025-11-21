"""Type definitions for storage subsystem.

Provides type annotations for storage operations.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

# Type alias for file-like objects that can be uploaded
# This could be bytes, file handle, or streaming content
UploadFile = bytes | str

# Type alias for downloaded file content
FileContent = bytes


@runtime_checkable
class FileProtocol(Protocol):
    """Protocol for file-like objects that can be read."""

    async def read(self) -> bytes:
        """Read the entire file content."""
        ...

    async def seek(self, offset: int) -> int:
        """Seek to a position in the file."""
        ...
