"""
PNG importer for QR Transfer — reconstructs files from QR PNG folders.

Reads a folder of ``qr_NNNN.png`` files (produced by ``PNGExporter``),
decodes each QR code, deserialises the packets, decompresses the payloads,
and writes the reconstructed file to disk.

Duplicate packet numbers are silently skipped.
Missing packets are reported in the return value for user notification.
SHA-256 is verified on the reconstructed file.

Usage::

    reader  = QRReader()
    importer = PNGImporter(reader)
    result = importer.import_folder(
        png_dir=Path("export_folder"),
        output_dir=Path("received"),
        on_progress=lambda cur, tot: print(f"{cur}/{tot}"),
    )
    if result.sha256_ok:
        print(f"Transfer complete: {result.output_path}")
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from app.core.chunker import FileMetadata
from app.core.compressor import CompressionMethod, Compressor
from app.core.integrity import verify_file_sha256
from app.core.packet import DataPacket, MetadataPacket, detect_packet_type, deserialize_any
from app.core.qr_reader import QRReader


class PNGImportError(Exception):
    """Raised when PNG import fails unrecoverably."""


@dataclass
class ImportResult:
    """Result of a completed (or partial) PNG import operation."""
    output_path:       Optional[Path]
    metadata:          Optional[FileMetadata]
    total_packets:     int
    received_packets:  int
    missing_packets:   list[int]          = field(default_factory=list)
    sha256_ok:         bool               = False
    error_message:     Optional[str]      = None

    @property
    def success(self) -> bool:
        return self.sha256_ok and not self.missing_packets


class PNGImporter:
    """
    Reconstruct a transferred file from a folder of QR PNG images.

    File ordering is determined by the numeric suffix of PNG filenames
    (``qr_0000.png``, ``qr_0001.png``, …).  Files with non-conforming
    names are skipped.

    Duplicate packet numbers are ignored (first occurrence wins).
    Corrupt QR codes (decode failure or CRC mismatch) are counted as missing.

    Attributes:
        reader:     ``QRReader`` instance for decoding.
        compressor: ``Compressor`` instance for decompression.
    """

    _PNG_PATTERN = re.compile(r"^qr_(\d+)\.png$", re.IGNORECASE)

    def __init__(
        self,
        reader:     Optional[QRReader]    = None,
        compressor: Optional[Compressor]  = None,
    ) -> None:
        """
        Initialise the importer.

        Args:
            reader:     QR reader (default: ``QRReader()``).
            compressor: Compressor (default: ``Compressor()``).
        """
        self.reader     = reader     or QRReader()
        self.compressor = compressor or Compressor()

    # ------------------------------------------------------------------
    def import_folder(
        self,
        png_dir:     Path,
        output_dir:  Path,
        on_progress: Optional[Callable[[int, int], None]] = None,
        cancelled:   Optional[Callable[[], bool]]         = None,
    ) -> ImportResult:
        """
        Reconstruct a file from all QR PNG images in *png_dir*.

        Args:
            png_dir:     Folder containing ``qr_NNNN.png`` files.
            output_dir:  Directory to write the reconstructed file.
            on_progress: Called with ``(processed, total_files)``.
            cancelled:   Callable returning ``True`` to abort.

        Returns:
            ``ImportResult`` with paths, stats, and verification status.

        Raises:
            PNGImportError: If no valid PNG files found or metadata packet missing.
        """
        if not png_dir.is_dir():
            raise PNGImportError(f"PNG directory not found: {png_dir}")

        # Collect and sort PNG files by numeric index
        png_files = self._collect_sorted_pngs(png_dir)
        if not png_files:
            raise PNGImportError(f"No QR PNG files found in: {png_dir}")

        output_dir.mkdir(parents=True, exist_ok=True)

        # ---- Step 1: Decode Packet 0 (MetadataPacket) ----
        metadata = self._read_metadata(png_files[0])
        if metadata is None:
            raise PNGImportError(
                f"Failed to decode MetadataPacket from {png_files[0].name}"
            )

        total_data_packets = metadata.total_packets
        output_path = output_dir / metadata.filename

        # ---- Step 2: Decode DataPackets ----
        received:    dict[int, bytes] = {}   # {packet_number: payload}
        total_files  = len(png_files)

        compression_method = CompressionMethod(
            metadata.compression_method
            if metadata.compression_method in ("none", "zstd", "lz4")
            else "none"
        )

        for idx, png_path in enumerate(png_files[1:], start=1):  # skip metadata frame
            if cancelled and cancelled():
                break
            if on_progress:
                on_progress(idx, total_files)

            raw = self._decode_png(png_path)
            if raw is None:
                continue  # Corrupt or unreadable — will be listed as missing

            try:
                pkt_type = detect_packet_type(raw)
            except ValueError:
                continue

            if pkt_type != "data":
                continue   # Skip unexpected packet types

            try:
                data_pkt = DataPacket.deserialize(raw)
            except ValueError:
                continue   # CRC or format error — treated as missing

            if data_pkt.packet_number not in received:
                payload = self.compressor.decompress(
                    data_pkt.payload, compression_method
                )
                received[data_pkt.packet_number] = payload

        # ---- Step 3: Write output file ----
        missing = [i for i in range(1, total_data_packets + 1) if i not in received]

        with open(output_path, "wb") as out_f:
            for pkt_num in range(1, total_data_packets + 1):
                if pkt_num in received:
                    out_f.write(received[pkt_num])

        # ---- Step 4: Verify SHA-256 ----
        sha256_ok = False
        if not missing and output_path.exists():
            sha256_ok = verify_file_sha256(output_path, metadata.sha256)

        return ImportResult(
            output_path=output_path,
            metadata=metadata,
            total_packets=total_data_packets,
            received_packets=len(received),
            missing_packets=missing,
            sha256_ok=sha256_ok,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _collect_sorted_pngs(self, directory: Path) -> list[Path]:
        """Return PNG files matching ``qr_NNNN.png``, sorted numerically."""
        files: list[tuple[int, Path]] = []
        for path in directory.iterdir():
            m = self._PNG_PATTERN.match(path.name)
            if m:
                files.append((int(m.group(1)), path))
        return [p for _, p in sorted(files)]

    def _decode_png(self, path: Path) -> Optional[bytes]:
        """Read a PNG file and decode the QR code inside it."""
        import cv2 as _cv2
        img = _cv2.imread(str(path))
        if img is None:
            return None
        return self.reader.decode(img)

    def _read_metadata(self, png_path: Path) -> Optional[FileMetadata]:
        """Decode Packet 0 and return ``FileMetadata``."""
        raw = self._decode_png(png_path)
        if raw is None:
            return None
        try:
            pkt_type = detect_packet_type(raw)
            if pkt_type != "metadata":
                return None
            meta_pkt = MetadataPacket.deserialize(raw)
            return FileMetadata.from_json(meta_pkt.metadata_json)
        except (ValueError, KeyError, Exception):
            return None
