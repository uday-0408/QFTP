"""
PNG export for QR Transfer — exports file packets as numbered PNG images.

Each QR code is saved as a separate PNG file:
    ``<output_dir>/qr_0000.png``  — MetadataPacket (Packet 0)
    ``<output_dir>/qr_0001.png``  — DataPacket 1
    …
    ``<output_dir>/qr_NNNN.png``  — DataPacket N

This allows "offline" transfers: copy the PNG folder to a USB drive or
cloud storage, then import it on the receiver using ``PNGImporter``.

The first file (``qr_0000.png``) always contains the MetadataPacket.
The last file is a synthetic END_OF_TX packet so the importer knows when
to stop.

Usage::

    gen = QRGenerator(box_size=10, border=4)
    exporter = PNGExporter(gen)
    exporter.export(
        file_path=Path("myfile.zip"),
        output_dir=Path("export_folder"),
        metadata=my_metadata,
        chunk_size=383,
        compression=CompressionMethod.ZSTD,
        on_progress=lambda cur, tot: print(f"{cur}/{tot}"),
    )
"""

from pathlib import Path
from typing import Callable, Optional

import cv2
import numpy as np

from app.core.chunker import FileChunker, FileMetadata
from app.core.compressor import CompressionMethod, Compressor
from app.core.flags import PacketFlags
from app.core.packet import DataPacket, MetadataPacket, TransferMode
from app.core.qr_generator import QRGenerator


class PNGExportError(Exception):
    """Raised when PNG export fails."""


class PNGExporter:
    """
    Export file data as a folder of numbered QR PNG images.

    Attributes:
        generator:    ``QRGenerator`` instance for QR code creation.
        compressor:   ``Compressor`` instance (shared across all chunks).
        qr_version:   QR version (1–40), or ``None`` for auto-select.
        ec_level:     Error-correction level string.
    """

    # Zero-padding width for filenames: qr_0001.png
    _FILENAME_PADDING: int = 4

    def __init__(
        self,
        generator:  Optional[QRGenerator] = None,
        compressor: Optional[Compressor]  = None,
        qr_version: Optional[int]         = None,
        ec_level:   str                   = "M",
    ) -> None:
        """
        Initialise the exporter.

        Args:
            generator:  QR generator (default: ``QRGenerator()``).
            compressor: Compressor instance (default: ``Compressor()``).
            qr_version: QR version, or ``None`` for auto.
            ec_level:   Error-correction level.
        """
        self.generator  = generator  or QRGenerator()
        self.compressor = compressor or Compressor()
        self.qr_version = qr_version
        self.ec_level   = ec_level

    # ------------------------------------------------------------------
    def export(
        self,
        file_path:   Path,
        output_dir:  Path,
        metadata:    FileMetadata,
        chunk_size:  int,
        compression: CompressionMethod              = CompressionMethod.NONE,
        on_progress: Optional[Callable[[int, int], None]] = None,
        cancelled:   Optional[Callable[[], bool]]   = None,
    ) -> int:
        """
        Export *file_path* as a folder of QR PNG images.

        Args:
            file_path:   Source file to export.
            output_dir:  Directory to write PNGs to (created if absent).
            metadata:    ``FileMetadata`` to embed in Packet 0.
            chunk_size:  Bytes per DataPacket payload.
            compression: Payload compression method.
            on_progress: Called with ``(current_packet, total_packets)``.
            cancelled:   Callable returning ``True`` to abort early.

        Returns:
            Total number of PNG files written (including metadata frame).

        Raises:
            PNGExportError: On file or encoding errors.
        """
        if not file_path.exists():
            raise PNGExportError(f"Source file not found: {file_path}")

        output_dir.mkdir(parents=True, exist_ok=True)
        chunker = FileChunker(file_path, chunk_size)
        total = len(chunker) + 1  # +1 for metadata frame

        # Determine flags for data packets
        data_flags = PacketFlags.NONE
        if compression != CompressionMethod.NONE:
            data_flags |= PacketFlags.COMPRESSED

        # ---- Packet 0: MetadataPacket ----
        meta_pkt = MetadataPacket.create(
            mode=TransferMode.from_name(metadata.transfer_mode),
            total_packets=len(chunker),
            metadata_json=metadata.to_json(),
        )
        self._save_frame(meta_pkt.serialize(), 0, output_dir)
        if on_progress:
            on_progress(0, total)

        # ---- Packets 1 … N: DataPackets ----
        for idx, chunk in chunker.chunks():
            if cancelled and cancelled():
                return idx + 1  # Return how many were written

            pkt_num = idx + 1
            payload = self.compressor.compress(chunk, compression)
            pkt = DataPacket(
                transfer_id=meta_pkt.transfer_id,
                packet_number=pkt_num,
                payload=payload,
                flags=data_flags,
            )
            self._save_frame(pkt.serialize(), pkt_num, output_dir)

            if on_progress:
                on_progress(pkt_num, total)

        return total

    # ------------------------------------------------------------------
    def _save_frame(self, data: bytes, index: int, output_dir: Path) -> Path:
        """
        Generate a QR code from *data* and save as a numbered PNG.

        Args:
            data:       Raw packet bytes.
            index:      Frame index (0 = metadata, 1+ = data packets).
            output_dir: Directory to write into.

        Returns:
            Path to the saved PNG file.
        """
        img: np.ndarray = self.generator.generate(
            data,
            version=self.qr_version,
            error_correction=self.ec_level,
        )
        filename = f"qr_{index:0{self._FILENAME_PADDING}d}.png"
        path = output_dir / filename
        success = cv2.imwrite(str(path), img)
        if not success:
            raise PNGExportError(f"Failed to write PNG: {path}")
        return path
