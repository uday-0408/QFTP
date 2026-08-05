"""Worker for reading files from video files."""

from pathlib import Path
from PySide6.QtCore import QThread, Signal

from app.core.video_reader import VideoReader
from app.core.transfer_history import TransferHistoryDB, TransferRecord
import time
from datetime import datetime


class VideoReadWorker(QThread):
    """
    Background worker for decoding a video file.
    """
    progress = Signal(int, int)
    metadata_received = Signal(object)
    finished_success = Signal(Path)
    finished_error = Signal(str)

    def __init__(self, video_path: Path, output_dir: Path) -> None:
        super().__init__()
        self.video_path = video_path
        self.output_dir = output_dir
        self._is_cancelled = False
        self._metadata_approved = None
        
        self.reader = VideoReader()

    def run(self) -> None:
        start_time = time.time()
        db = TransferHistoryDB()
        try:
            def handle_metadata(meta):
                self.metadata_received.emit(meta)
                # Wait for UI to approve/reject
                while self._metadata_approved is None and not self._is_cancelled:
                    time.sleep(0.1)
                if self._is_cancelled or self._metadata_approved is False:
                    return False
                return True
                
            out_path = self.reader.read(
                video_path=self.video_path,
                output_dir=self.output_dir,
                on_metadata=handle_metadata,
                on_progress=lambda current, total: self.progress.emit(current, total),
                is_cancelled=lambda: self._is_cancelled
            )
            duration = time.time() - start_time
            size = out_path.stat().st_size if out_path.exists() else 0
            db.log_transfer(TransferRecord(
                id=None, transfer_id="video-recv", filename=out_path.name,
                direction="receive", mode="video", status="success",
                size_bytes=size, timestamp=datetime.now().isoformat(),
                duration_seconds=duration, error_message=""
            ))
            self.finished_success.emit(out_path)
            
        except InterruptedError:
            duration = time.time() - start_time
            db.log_transfer(TransferRecord(
                id=None, transfer_id="video-recv", filename="Unknown",
                direction="receive", mode="video", status="cancelled",
                size_bytes=0, timestamp=datetime.now().isoformat(),
                duration_seconds=duration, error_message="Cancelled by user"
            ))
            self.finished_error.emit("Video reading cancelled.")
        except Exception as e:
            duration = time.time() - start_time
            db.log_transfer(TransferRecord(
                id=None, transfer_id="video-recv", filename="Unknown",
                direction="receive", mode="video", status="failed",
                size_bytes=0, timestamp=datetime.now().isoformat(),
                duration_seconds=duration, error_message=str(e)
            ))
            self.finished_error.emit(str(e))

    def cancel(self) -> None:
        self._is_cancelled = True

    def approve_metadata(self) -> None:
        self._metadata_approved = True

    def reject_metadata(self) -> None:
        self._metadata_approved = False
