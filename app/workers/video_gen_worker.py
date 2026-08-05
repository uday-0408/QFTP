"""Worker for generating video files from files/folders."""

from pathlib import Path
from PySide6.QtCore import QThread, Signal

from app.core.video_generator import VideoGenerator
from app.core.transfer_history import TransferHistoryDB, TransferRecord
import time
from datetime import datetime


class VideoGenWorker(QThread):
    """
    Background worker for generating a video file.
    """
    progress = Signal(int, int)
    finished_success = Signal(Path)
    finished_error = Signal(str)

    def __init__(self, file_path: Path, output_video: Path, is_folder: bool = False, fps: float = 10.0) -> None:
        super().__init__()
        self.file_path = file_path
        self.output_video = output_video
        self.is_folder = is_folder
        self._is_cancelled = False
        
        self.generator = VideoGenerator(fps=fps, qr_version=None)

    def run(self) -> None:
        start_time = time.time()
        db = TransferHistoryDB()
        try:
            out_path = self.generator.generate(
                file_path=self.file_path,
                output_video=self.output_video,
                chunk_size=150,
                is_folder=self.is_folder,
                original_folder_name=self.file_path.name if self.is_folder else "",
                on_progress=lambda current, total: self.progress.emit(current, total),
                is_cancelled=lambda: self._is_cancelled
            )
            duration = time.time() - start_time
            size = self.file_path.stat().st_size if self.file_path.exists() else 0
            db.log_transfer(TransferRecord(
                id=None, transfer_id="video-gen", filename=self.file_path.name,
                direction="send", mode="video", status="success",
                size_bytes=size, timestamp=datetime.now().isoformat(),
                duration_seconds=duration, error_message=""
            ))
            self.finished_success.emit(out_path)
            
        except InterruptedError:
            duration = time.time() - start_time
            size = self.file_path.stat().st_size if self.file_path.exists() else 0
            db.log_transfer(TransferRecord(
                id=None, transfer_id="video-gen", filename=self.file_path.name,
                direction="send", mode="video", status="cancelled",
                size_bytes=size, timestamp=datetime.now().isoformat(),
                duration_seconds=duration, error_message="Cancelled by user"
            ))
            self.finished_error.emit("Video generation cancelled.")
        except Exception as e:
            duration = time.time() - start_time
            size = self.file_path.stat().st_size if self.file_path.exists() else 0
            db.log_transfer(TransferRecord(
                id=None, transfer_id="video-gen", filename=self.file_path.name,
                direction="send", mode="video", status="failed",
                size_bytes=size, timestamp=datetime.now().isoformat(),
                duration_seconds=duration, error_message=str(e)
            ))
            self.finished_error.emit(str(e))

    def cancel(self) -> None:
        self._is_cancelled = True
