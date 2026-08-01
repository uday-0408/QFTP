"""Worker for generating video files from files/folders."""

from pathlib import Path
from PySide6.QtCore import QThread, Signal

from app.core.video_generator import VideoGenerator


class VideoGenWorker(QThread):
    """
    Background worker for generating a video file.
    """
    progress = Signal(int, int)
    finished_success = Signal(Path)
    finished_error = Signal(str)

    def __init__(self, file_path: Path, output_video: Path, is_folder: bool = False) -> None:
        super().__init__()
        self.file_path = file_path
        self.output_video = output_video
        self.is_folder = is_folder
        self._is_cancelled = False
        
        self.generator = VideoGenerator(fps=10.0, qr_version=None)

    def run(self) -> None:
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
            self.finished_success.emit(out_path)
            
        except InterruptedError:
            self.finished_error.emit("Video generation cancelled.")
        except Exception as e:
            self.finished_error.emit(str(e))

    def cancel(self) -> None:
        self._is_cancelled = True
