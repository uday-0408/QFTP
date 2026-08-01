"""Worker for reading files from video files."""

from pathlib import Path
from PySide6.QtCore import QThread, Signal

from app.core.video_reader import VideoReader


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
        try:
            def handle_metadata(meta):
                self.metadata_received.emit(meta)
                # Wait for UI to approve/reject
                import time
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
            self.finished_success.emit(out_path)
            
        except InterruptedError:
            self.finished_error.emit("Video reading cancelled.")
        except Exception as e:
            self.finished_error.emit(str(e))

    def cancel(self) -> None:
        self._is_cancelled = True

    def approve_metadata(self) -> None:
        self._metadata_approved = True

    def reject_metadata(self) -> None:
        self._metadata_approved = False
