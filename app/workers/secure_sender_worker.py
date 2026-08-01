"""Worker thread for Live QR Transfer (Sender)."""

import queue
from pathlib import Path
from typing import Optional, Callable

import numpy as np
from PySide6.QtCore import QThread, Signal

from app.core.protocol.transfer_session import TransferSession
from app.core.protocol.transports.live_transport import LiveQRTransport
from app.core.transfer_history import TransferHistoryDB, TransferRecord
import queue
import time
from datetime import datetime


class SecureSenderWorker(QThread):
    """
    Background worker for sending a file via Live QR.

    Signals:
        frame_ready (np.ndarray): Emitted when a new QR frame should be shown.
        progress (int, int): current_packet, total_packets
        finished_success (): transfer complete
        finished_error (str): error message
    """
    frame_ready = Signal(np.ndarray)
    progress = Signal(int, int)
    finished_success = Signal()
    finished_error = Signal(str)

    def __init__(
        self,
        file_path: Path,
        qr_version: Optional[int] = None,
        fps: float = 10.0,
        is_folder: bool = False,
    ) -> None:
        super().__init__()
        self.file_path = file_path
        self.qr_version = qr_version
        self.fps = fps
        self.is_folder = is_folder
        self.frame_queue: queue.Queue = queue.Queue()
        self._is_cancelled = False
        self.protocol = None
        self._temp_dir = None

    def run(self) -> None:
        try:
            import tempfile
            from app.core.folder_packer import FolderPacker
            
            actual_path = self.file_path
            original_folder_name = ""
            
            if self.is_folder:
                self._temp_dir = tempfile.TemporaryDirectory()
                temp_zip = Path(self._temp_dir.name) / f"{self.file_path.name}.zip"
                packer = FolderPacker()
                actual_path = packer.pack(self.file_path, temp_zip)
                original_folder_name = self.file_path.name

            # Create Transport
            from app.core.protocol.transports.secure_transport import SecureQRTransport
            transport = SecureQRTransport(
                on_frame_out=self._emit_frame, 
                frame_in_queue=self.frame_queue,
                frame_rate=self.fps
            )

            # Create Protocol
            from app.core.protocol.secure_protocol import SecureProtocol
            self.protocol = SecureProtocol(transport=transport, qr_version=self.qr_version)

            # Start transfer
            self.start_time = time.time()
            self.db = TransferHistoryDB()
            
            def handle_success(session=None):
                duration = time.time() - self.start_time
                size = actual_path.stat().st_size if actual_path.exists() else 0
                self.db.log_transfer(TransferRecord(
                    id=None, transfer_id="secure-send", filename=self.file_path.name,
                    direction="send", mode="secure", status="success",
                    size_bytes=size, timestamp=datetime.now().isoformat(),
                    duration_seconds=duration, error_message=""
                ))
                self.finished_success.emit()
                
            def handle_error(err):
                duration = time.time() - self.start_time
                size = actual_path.stat().st_size if actual_path.exists() else 0
                self.db.log_transfer(TransferRecord(
                    id=None, transfer_id="secure-send", filename=self.file_path.name,
                    direction="send", mode="secure", status="failed",
                    size_bytes=size, timestamp=datetime.now().isoformat(),
                    duration_seconds=duration, error_message=err
                ))
                self.finished_error.emit(err)
                
            self.protocol.start_send(
                file_path=actual_path,
                chunk_size=150, # Example default
                on_progress=lambda curr, tot: self.progress.emit(curr, tot),
                on_error=handle_error,
                on_complete=handle_success,
                is_cancelled=lambda: self._is_cancelled,
                is_folder=self.is_folder,
                original_folder_name=original_folder_name
            )
            
            if self._is_cancelled:
                duration = time.time() - self.start_time
                size = actual_path.stat().st_size if actual_path.exists() else 0
                self.db.log_transfer(TransferRecord(
                    id=None, transfer_id="secure-send", filename=self.file_path.name,
                    direction="send", mode="secure", status="cancelled",
                    size_bytes=size, timestamp=datetime.now().isoformat(),
                    duration_seconds=duration, error_message="Cancelled by user"
                ))

        except Exception as e:
            if not self._is_cancelled:
                self.finished_error.emit(str(e))
        finally:
            if self._temp_dir:
                self._temp_dir.cleanup()

    def cancel(self) -> None:
        """Cancel the transfer."""
        self._is_cancelled = True
        if hasattr(self, 'protocol') and self.protocol:
            self.protocol.cancel()

    def _emit_frame(self, frame: np.ndarray) -> None:
        """Callback from transport to emit frame to UI."""
        if not self._is_cancelled:
            self.frame_ready.emit(frame)
