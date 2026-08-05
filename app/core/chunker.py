"""
File chunking and metadata for the QR Transfer protocol.

``FileMetadata`` is the single source of truth about a transferred
file/folder.  It is serialised as JSON and placed inside the
``MetadataPacket`` (Packet 0).

``FileChunker`` reads a file sequentially and yields raw byte chunks.
Compression is applied *after* chunking, at the protocol layer.
"""

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Generator, Iterator

from app.core.integrity import compute_sha256_stream
from app.core.packet import PROTOCOL_VERSION


# ---------------------------------------------------------------------------
# FileMetadata
# ---------------------------------------------------------------------------

@dataclass
class FileMetadata:
    """
    Complete metadata about a file (or folder) being transferred.

    This is serialised as JSON and placed into ``MetadataPacket.metadata_json``.
    All fields required for the receiver to reconstruct the original file are
    stored here, keeping DataPackets as slim as possible.

    Attributes:
        filename:            Base filename (or folder name + ".zip" for folders).
        extension:           File extension including the dot, e.g. ``".png"``.
        filesize:            Total bytes of the (post-compression) stream.
        original_filesize:   Uncompressed bytes (same as ``filesize`` if no compression).
        sha256:              SHA-256 hex digest of the *original* uncompressed file.
        chunk_size:          Payload bytes per DataPacket.
        total_packets:       Number of DataPackets (excludes Packet 0).
        protocol_version:    Protocol version byte (currently ``0x01``).
        transfer_mode:       ``"live"``, ``"secure"``, or ``"video"``.
        compression_method:  ``"none"``, ``"zstd"``, or ``"lz4"``.
        encryption_method:   ``"none"`` or ``"aes256"`` (future).
        creation_timestamp:  Unix timestamp of transfer initiation.
        is_folder:           ``True`` when the source is a directory (ZIP packed).
        original_folder_name: Original directory name before ZIP packing.
    """

    filename:             str
    extension:            str
    filesize:             int
    original_filesize:    int
    sha256:               str
    chunk_size:           int
    total_packets:        int
    protocol_version:     int   = PROTOCOL_VERSION
    transfer_mode:        str   = "live"
    compression_method:   str   = "none"
    encryption_method:    str   = "none"
    creation_timestamp:   float = field(default_factory=time.time)
    is_folder:            bool  = False
    original_folder_name: str   = ""

    # ------------------------------------------------------------------
    def to_json(self) -> str:
        """
        Serialise to a compact JSON string.

        Returns:
            Compact JSON without extra whitespace.
        """
        return json.dumps(asdict(self), separators=(",", ":"))

    # ------------------------------------------------------------------
    @classmethod
    def from_json(cls, json_str: str) -> "FileMetadata":
        """
        Deserialise from a JSON string.

        Args:
            json_str: JSON string produced by ``to_json()``.

        Returns:
            A ``FileMetadata`` instance.

        Raises:
            KeyError:  If required fields are missing.
            json.JSONDecodeError: If the string is not valid JSON.
        """
        data: dict = json.loads(json_str)
        return cls(**data)

    # ------------------------------------------------------------------
    @classmethod
    def from_file(
        cls,
        path: Path,
        chunk_size: int,
        transfer_mode: str = "live",
        compression_method: str = "none",
        encryption_method: str = "none",
        is_folder: bool = False,
        original_folder_name: str = "",
    ) -> "FileMetadata":
        """
        Build ``FileMetadata`` by inspecting an on-disk file.

        SHA-256 is computed via streaming so large files are handled safely.

        Args:
            path:                Path to the source file.
            chunk_size:          Payload bytes per DataPacket.
            transfer_mode:       Transfer mode string.
            compression_method:  Compression algorithm name.
            encryption_method:   Encryption algorithm name (future).
            is_folder:           Whether this is a folder packed as ZIP.
            original_folder_name: Original folder name (when ``is_folder=True``).

        Returns:
            Fully populated ``FileMetadata``.
        """
        size: int = path.stat().st_size
        sha256: str = compute_sha256_stream(path)
        total_pkts: int = _count_chunks(size, chunk_size)

        return cls(
            filename=path.name,
            extension=path.suffix,
            filesize=size,
            original_filesize=size,
            sha256=sha256,
            chunk_size=chunk_size,
            total_packets=total_pkts,
            transfer_mode=transfer_mode,
            compression_method=compression_method,
            encryption_method=encryption_method,
            is_folder=is_folder,
            original_folder_name=original_folder_name,
        )


# ---------------------------------------------------------------------------
# FileChunker
# ---------------------------------------------------------------------------

class FileChunker:
    """
    Read a file sequentially, yielding fixed-size byte chunks.

    Each yielded chunk is exactly ``chunk_size`` bytes, except potentially
    the last chunk which may be smaller.  Compression is *not* applied
    here — that happens in the protocol layer after chunking.

    Example::

        chunker = FileChunker(path, chunk_size=512)
        for i, chunk in enumerate(chunker):
            packet = DataPacket(transfer_id, i + 1, chunk)

    Attributes:
        path:       Path to the source file.
        chunk_size: Maximum bytes per yielded chunk.
        file_size:  Total file size in bytes.
        total_chunks: Total number of chunks that will be yielded.
    """

    def __init__(self, path: Path, chunk_size: int) -> None:
        """
        Initialise the chunker.

        Args:
            path:       Path to the file to read.
            chunk_size: Bytes per chunk (must be > 0).

        Raises:
            FileNotFoundError: If *path* does not exist.
            ValueError:        If *chunk_size* ≤ 0.
        """
        if chunk_size <= 0:
            raise ValueError(f"chunk_size must be > 0, got {chunk_size}")
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        self.path:         Path = path
        self.chunk_size:   int  = chunk_size
        self.file_size:    int  = path.stat().st_size
        self.total_chunks: int  = _count_chunks(self.file_size, chunk_size)

    # ------------------------------------------------------------------
    def __iter__(self) -> Iterator[bytes]:
        """Yield successive chunks from the file."""
        with open(self.path, "rb") as fh:
            while True:
                chunk: bytes = fh.read(self.chunk_size)
                if not chunk:
                    break
                yield chunk

    # ------------------------------------------------------------------
    def __len__(self) -> int:
        """Return the total number of chunks."""
        return self.total_chunks

    # ------------------------------------------------------------------
    def chunks(self) -> Generator[tuple[int, bytes], None, None]:
        """
        Yield ``(chunk_index, chunk_bytes)`` pairs.

        Chunk index is 0-based; add 1 for the DataPacket's 1-based
        ``packet_number``.

        Yields:
            Tuples of ``(index, data)``.
        """
        for index, chunk in enumerate(self):
            yield index, chunk


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _count_chunks(file_size: int, chunk_size: int) -> int:
    """Return the number of chunks needed to cover *file_size* bytes."""
    if file_size == 0:
        return 0
    return (file_size + chunk_size - 1) // chunk_size
