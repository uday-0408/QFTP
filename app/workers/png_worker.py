"""
Worker threads for PNG Export and Import operations.

These QThread subclasses run the CPU-intensive export/import loops
in the background, keeping the UI responsive. They emit signals for
progress updates, completion, and errors.
"""

from pathlib import Path
from typing import Optional

from PySide6.QtCore import QThread, Signal

from app.core.chunker import FileMetadata
from app.core.compressor import CompressionMethod
from app.core.png_exporter import PNGExporter
from app.core.png_importer import PNGImporter, ImportResult


class PNGExportWorker(QThread):
    """
    Background worker for exporting a file to QR PNGs.

    Signals:
        progress (int, int): current_packet, total_packets
        finished_success (int): total PNGs written
        finished_error (str): error message
    """
    progress = Signal(int, int)
    finished_success = Signal(int)
    finished_error = Signal(str)

    def __init__(
        self,
        file_path: Path,
        output_dir: Path,
        metadata: FileMetadata,
        chunk_size: int,
        compression: CompressionMethod,
        qr_version: Optional[int] = None,
        ec_level: str = "M",
    ) -> None:
        super().__init__()
        self.file_path = file_path
        self.output_dir = output_dir
        self.metadata = metadata
        self.chunk_size = chunk_size
        self.compression = compression
        self.qr_version = qr_version
        self.ec_level = ec_level
        self._is_cancelled = False

    def run(self) -> None:
        try:
            exporter = PNGExporter(qr_version=self.qr_version, ec_level=self.ec_level)
            total = exporter.export(
                file_path=self.file_path,
                output_dir=self.output_dir,
                metadata=self.metadata,
                chunk_size=self.chunk_size,
                compression=self.compression,
                on_progress=lambda c, t: self.progress.emit(c, t),
                cancelled=lambda: self._is_cancelled,
            )
            if not self._is_cancelled:
                self.finished_success.emit(total)
        except Exception as e:
            self.finished_error.emit(str(e))

    def cancel(self) -> None:
        """Request the export operation to abort."""
        self._is_cancelled = True


class PNGImportWorker(QThread):
    """
    Background worker for importing a file from QR PNGs.

    Signals:
        progress (int, int): current_file, total_files
        finished_success (ImportResult): import results
        finished_error (str): error message
    """
    progress = Signal(int, int)
    finished_success = Signal(object)  # ImportResult
    finished_error = Signal(str)

    def __init__(self, png_dir: Path, output_dir: Path) -> None:
        super().__init__()
        self.png_dir = png_dir
        self.output_dir = output_dir
        self._is_cancelled = False

    def run(self) -> None:
        try:
            importer = PNGImporter()
            result = importer.import_folder(
                png_dir=self.png_dir,
                output_dir=self.output_dir,
                on_progress=lambda c, t: self.progress.emit(c, t),
                cancelled=lambda: self._is_cancelled,
            )
            if not self._is_cancelled:
                self.finished_success.emit(result)
        except Exception as e:
            self.finished_error.emit(str(e))

    def cancel(self) -> None:
        """Request the import operation to abort."""
        self._is_cancelled = True
