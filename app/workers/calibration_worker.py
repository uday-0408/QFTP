"""Worker thread for camera calibration."""

import cv2
import numpy as np
from PySide6.QtCore import QThread, Signal

from app.core.camera_calibrator import CameraCalibrator


class CalibrationWorker(QThread):
    """
    Captures camera frames and runs them through the calibrator.
    Emits frames and read rate stats to the UI.
    """
    
    frame_ready = Signal(np.ndarray)
    rate_updated = Signal(str)
    error = Signal(str)

    def __init__(self, camera_index: int = 0) -> None:
        super().__init__()
        self.camera_index = camera_index
        self._is_cancelled = False
        self.calibrator = CameraCalibrator()

    def run(self) -> None:
        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            self.error.emit(f"Could not open camera {self.camera_index}")
            return

        self.calibrator.start()

        while not self._is_cancelled:
            ret, frame = cap.read()
            if not ret:
                continue

            # Emit the raw frame for the UI to display
            self.frame_ready.emit(frame)

            # Process the frame for QR codes
            self.calibrator.process_frame(frame)
            
            # Get the rate
            rate = self.calibrator.get_read_rate()
            if rate >= 0:
                self.rate_updated.emit(f"Read Rate: {rate:.1f} frames/sec")

        cap.release()

    def cancel(self) -> None:
        """Stop the camera capture."""
        self._is_cancelled = True
