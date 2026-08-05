"""
Data integrity utilities for QR Transfer.

Provides CRC32 (per-packet) and SHA-256 (end-to-end file) verification.
All functions are pure and stateless — safe to call from any thread.
"""

import hashlib
import zlib
from pathlib import Path

# Streaming chunk size for large-file SHA-256 computation
_STREAM_CHUNK: int = 65_536  # 64 KiB


def compute_crc32(data: bytes) -> int:
    """
    Compute CRC32 checksum of *data*.

    Uses Python's ``zlib.crc32`` masked to an unsigned 32-bit integer so the
    result is always positive and platform-independent.

    Args:
        data: Byte string to checksum.

    Returns:
        Unsigned 32-bit CRC32 value.
    """
    return zlib.crc32(data) & 0xFFFF_FFFF


def compute_sha256(data: bytes) -> str:
    """
    Compute SHA-256 hash of *data* and return as a lowercase hex string.

    Args:
        data: Byte string to hash.

    Returns:
        64-character lowercase hex digest.
    """
    return hashlib.sha256(data).hexdigest()


def compute_sha256_stream(path: Path) -> str:
    """
    Compute SHA-256 hash of the file at *path* using streaming reads.

    Safe for arbitrarily large files — only ``_STREAM_CHUNK`` bytes are
    held in memory at once.

    Args:
        path: Path to the file.

    Returns:
        64-character lowercase hex digest.

    Raises:
        FileNotFoundError: If *path* does not exist.
        OSError: On read errors.
    """
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(_STREAM_CHUNK)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def verify_file_sha256(path: Path, expected: str) -> bool:
    """
    Verify the SHA-256 hash of a file against an expected value.

    Comparison is case-insensitive.

    Args:
        path:     Path to the file to verify.
        expected: Expected SHA-256 hex digest.

    Returns:
        ``True`` if hashes match, ``False`` otherwise.
    """
    actual = compute_sha256_stream(path)
    return actual == expected.lower()
