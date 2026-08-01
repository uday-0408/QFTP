"""
Compression layer for the QR Transfer protocol.

Payload data is compressed *before* being split into chunks, reducing the
total number of QR codes required for a transfer.

Supported methods
    none  — passthrough, no compression
    zstd  — Zstandard (``zstandard`` library) — best ratio, good speed
    lz4   — LZ4 (``lz4`` library) — fastest, moderate ratio

Both third-party libraries are optional at import time; if missing, attempting
to use that method raises ``CompressionError`` with a helpful message.

Usage::

    c = Compressor()
    compressed = c.compress(data, CompressionMethod.ZSTD)
    original   = c.decompress(compressed, CompressionMethod.ZSTD)
"""

from enum import Enum
from typing import Optional


class CompressionMethod(Enum):
    """Supported compression algorithms."""
    NONE = "none"   # No compression — raw passthrough
    ZSTD = "zstd"   # Zstandard — best ratio, good speed
    LZ4  = "lz4"    # LZ4 — fastest, moderate ratio


class CompressionError(Exception):
    """Raised when compression or decompression fails."""


class Compressor:
    """
    Compress and decompress byte payloads.

    All methods are stateless and thread-safe.  Compression context objects
    are created per-call to avoid shared state across threads.

    Attributes:
        zstd_level: Zstandard compression level (1 = fast, 22 = best; default 3).
    """

    def __init__(self, zstd_level: int = 3) -> None:
        """
        Initialise the compressor.

        Args:
            zstd_level: Zstandard compression level (1–22).
        """
        self.zstd_level: int = zstd_level

    # ------------------------------------------------------------------
    def compress(self, data: bytes, method: CompressionMethod) -> bytes:
        """
        Compress *data* using the specified *method*.

        Args:
            data:   Raw bytes to compress.
            method: Compression algorithm to use.

        Returns:
            Compressed bytes.  For ``NONE``, returns *data* unchanged.

        Raises:
            CompressionError: If the library is unavailable or compression fails.
        """
        if method == CompressionMethod.NONE:
            return data
        if method == CompressionMethod.ZSTD:
            return self._compress_zstd(data)
        if method == CompressionMethod.LZ4:
            return self._compress_lz4(data)
        raise CompressionError(f"Unknown compression method: {method}")

    # ------------------------------------------------------------------
    def decompress(self, data: bytes, method: CompressionMethod) -> bytes:
        """
        Decompress *data* using the specified *method*.

        Args:
            data:   Compressed bytes.
            method: The algorithm that was used to compress *data*.

        Returns:
            Decompressed bytes.  For ``NONE``, returns *data* unchanged.

        Raises:
            CompressionError: If the library is unavailable or decompression fails.
        """
        if method == CompressionMethod.NONE:
            return data
        if method == CompressionMethod.ZSTD:
            return self._decompress_zstd(data)
        if method == CompressionMethod.LZ4:
            return self._decompress_lz4(data)
        raise CompressionError(f"Unknown compression method: {method}")

    # ------------------------------------------------------------------
    def estimate_ratio(self, sample: bytes, method: CompressionMethod) -> float:
        """
        Estimate compression ratio for *sample* data.

        Args:
            sample: Representative sample bytes (≤ 64 KiB recommended).
            method: Compression algorithm to test.

        Returns:
            Compression ratio as ``compressed_size / original_size``.
            Values < 1.0 mean compression improved the size.
            Returns 1.0 for empty samples or ``NONE`` method.
        """
        if not sample or method == CompressionMethod.NONE:
            return 1.0
        try:
            compressed: bytes = self.compress(sample, method)
            return len(compressed) / len(sample)
        except CompressionError:
            return 1.0

    # ------------------------------------------------------------------
    def best_method(self, sample: bytes) -> CompressionMethod:
        """
        Determine the compression method that gives the best ratio for *sample*.

        Tries ZSTD and LZ4; falls back to NONE if both are unavailable.

        Args:
            sample: Representative sample (≤ 64 KiB).

        Returns:
            The ``CompressionMethod`` with the best estimated ratio.
        """
        best_method:  CompressionMethod = CompressionMethod.NONE
        best_ratio:   float             = 1.0

        for method in (CompressionMethod.ZSTD, CompressionMethod.LZ4):
            ratio = self.estimate_ratio(sample, method)
            if ratio < best_ratio:
                best_ratio  = ratio
                best_method = method

        return best_method

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _compress_zstd(self, data: bytes) -> bytes:
        try:
            import zstandard as zstd  # type: ignore[import]
        except ImportError:
            raise CompressionError(
                "zstandard is not installed. Run: pip install zstandard"
            )
        try:
            cctx = zstd.ZstdCompressor(level=self.zstd_level)
            return cctx.compress(data)
        except Exception as exc:
            raise CompressionError(f"ZSTD compression failed: {exc}") from exc

    def _decompress_zstd(self, data: bytes) -> bytes:
        try:
            import zstandard as zstd  # type: ignore[import]
        except ImportError:
            raise CompressionError(
                "zstandard is not installed. Run: pip install zstandard"
            )
        try:
            dctx = zstd.ZstdDecompressor()
            return dctx.decompress(data)
        except Exception as exc:
            raise CompressionError(f"ZSTD decompression failed: {exc}") from exc

    def _compress_lz4(self, data: bytes) -> bytes:
        try:
            import lz4.frame  # type: ignore[import]
        except ImportError:
            raise CompressionError(
                "lz4 is not installed. Run: pip install lz4"
            )
        try:
            return lz4.frame.compress(data)
        except Exception as exc:
            raise CompressionError(f"LZ4 compression failed: {exc}") from exc

    def _decompress_lz4(self, data: bytes) -> bytes:
        try:
            import lz4.frame  # type: ignore[import]
        except ImportError:
            raise CompressionError(
                "lz4 is not installed. Run: pip install lz4"
            )
        try:
            return lz4.frame.decompress(data)
        except Exception as exc:
            raise CompressionError(f"LZ4 decompression failed: {exc}") from exc
