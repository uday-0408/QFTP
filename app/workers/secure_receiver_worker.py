"""Worker thread for Live QR Transfer (Receiver)."""

import queue
from pathlib import Path
from typing import Optional

import numpy as np
from PySide6.QtCore import QThread, Signal

from app.core.protocol.transfer_session import TransferSession
from app.core.protocol.transports.live_transport import LiveQRTransport
from app.core.chunker import FileMetadata
from app.core.transfer_history import TransferHistoryDB, TransferRecord
import time
from datetime import datetime


class SecureReceiverWorker(QThread):
    """
    Background worker for receiving a file via Live QR.

    Signals:
        progress (int, int): current_packet, total_packets
        metadata_received (FileMetadata): Emitted when metadata packet is decoded
        finished_success (Path): Output file path
        finished_error (str): Error message
    """
    progress = Signal(int, int)
    frame_ready = Signal(np.ndarray)
    metadata_received = Signal(object)  # FileMetadata
    finished_success = Signal(Path)
    finished_error = Signal(str)

    def __init__(self, output_dir: Path) -> None:
        super().__init__()
        self.output_dir = output_dir
        self.frame_queue = queue.Queue(maxsize=10)
        self._is_cancelled = False
        self.session = None

    def push_frame(self, frame: np.ndarray) -> None:
        """Called by the UI thread to push camera frames into the decode queue."""
        if not self._is_cancelled:
            try:
                self.frame_queue.put_nowait(frame)
            except queue.Full:
                pass  # Drop frames if queue is full

    def run(self) -> None:
        try:
            from app.core.protocol.transports.secure_transport import SecureQRTransport
            transport = SecureQRTransport(
                on_frame_out=self._emit_frame, 
                frame_in_queue=self.frame_queue,
                frame_rate=10.0
            )
            from app.core.protocol.secure_protocol import SecureProtocol
            self.protocol = SecureProtocol(transport=transport)
            
            self.start_time = time.time()
            self.db = TransferHistoryDB()
            
            def handle_metadata(meta):
                self.metadata_received.emit(meta)
                return True
                
            def handle_complete(path: str):
                output_path = Path(path)
                meta = None
                if hasattr(self.protocol, '_last_session') and self.protocol._last_session:
                    meta = self.protocol._last_session.metadata
                    if meta.is_folder:
                        from app.core.folder_packer import FolderPacker
                        packer = FolderPacker()
                        target_dir = self.output_dir
                        packer.unpack(output_path, target_dir)
                        output_path.unlink(missing_ok=True)
                        output_path = target_dir / meta.original_folder_name
                        
                duration = time.time() - self.start_time
                size = output_path.stat().st_size if output_path.exists() else 0
                self.db.log_transfer(TransferRecord(
                    id=None, transfer_id="secure-recv", filename=output_path.name,
                    direction="receive", mode="secure", status="success",
                    size_bytes=size, timestamp=datetime.now().isoformat(),
                    duration_seconds=duration, error_message=""
                ))
                self.finished_success.emit(output_path)
                
            def handle_error(err):
                duration = time.time() - self.start_time
                self.db.log_transfer(TransferRecord(
                    id=None, transfer_id="secure-recv", filename="Unknown",
                    direction="receive", mode="secure", status="failed",
                    size_bytes=0, timestamp=datetime.now().isoformat(),
                    duration_seconds=duration, error_message=err
                ))
                self.finished_error.emit(err)
                
            self.protocol.start_receive(
                output_dir=self.output_dir,
                on_progress=lambda curr, tot: self.progress.emit(curr, tot),
                on_error=handle_error,
                on_complete=handle_complete,
                on_metadata=handle_metadata,
                is_cancelled=lambda: self._is_cancelled
            )
            
            if self._is_cancelled:
                duration = time.time() - self.start_time
                self.db.log_transfer(TransferRecord(
                    id=None, transfer_id="secure-recv", filename="Unknown",
                    direction="receive", mode="secure", status="cancelled",
                    size_bytes=0, timestamp=datetime.now().isoformat(),
                    duration_seconds=duration, error_message="Cancelled by user"
                ))
            
        except Exception as e:
            if not self._is_cancelled:
                self.finished_error.emit(str(e))

    def cancel(self) -> None:
        self._is_cancelled = True
        if hasattr(self, 'protocol') and self.protocol:
            self.protocol.cancel()

    def _emit_frame(self, frame: np.ndarray) -> None:
        """Callback from transport to emit frame to UI."""
        self.frame_ready.emit(frame)
