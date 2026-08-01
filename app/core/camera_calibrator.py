"""Camera calibrator for testing read rate and positioning."""

import time
import cv2
import numpy as np

from app.core.qr_reader import QRReader


class CameraCalibrator:
    """
    Evaluates camera framing and QR decode rate.
    """

    def __init__(self) -> None:
        self.reader = QRReader(preprocess=True)
        self.decodes = 0
        self.start_time = 0.0
        self.last_reset = 0.0

    def start(self) -> None:
        """Start or reset the calibration timer."""
        self.start_time = time.time()
        self.last_reset = self.start_time
        self.decodes = 0

    def process_frame(self, frame: np.ndarray) -> bool:
        """
        Process a single frame.

        Returns:
            True if a QR code was successfully decoded.
        """
        if frame is None or frame.size == 0:
            return False

        decoded = self.reader.decode(frame)
        if decoded:
            self.decodes += 1
            return True
        return False

    def get_read_rate(self) -> float:
        """Calculate successful decodes per second over the last window."""
        now = time.time()
        elapsed = now - self.last_reset
        if elapsed < 1.0:
            return -1.0  # Not enough time to calculate rate
            
        rate = self.decodes / elapsed
        
        # Reset rolling window every 3 seconds
        if elapsed >= 3.0:
            self.decodes = 0
            self.last_reset = now
            
        return rate
