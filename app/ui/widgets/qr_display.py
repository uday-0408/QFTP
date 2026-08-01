"""QRDisplay widget for showing OpenCV BGR numpy arrays."""

import numpy as np
import cv2
from PySide6.QtWidgets import QLabel, QSizePolicy
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtCore import Qt

from app.ui.theme import Theme


class QRDisplay(QLabel):
    """
    Widget to display QR codes or camera frames.
    Accepts BGR NumPy arrays.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setFixedSize(400, 400)
        self.setStyleSheet(f"background-color: {Theme.BACKGROUND}; border: 1px solid {Theme.BORDER}; border-radius: 8px;")
        
        # Display placeholder initially
        self.setText("Waiting for video feed...")
        self.setStyleSheet(f"color: {Theme.TEXT_SECONDARY}; background-color: {Theme.BACKGROUND};")

    def set_frame(self, frame: np.ndarray) -> None:
        """
        Update the displayed image.
        
        Args:
            frame: (H, W, 3) BGR NumPy array (uint8).
        """
        if frame is None or frame.size == 0:
            return

        # Convert BGR to RGB
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        bytes_per_line = ch * w

        # Create QImage
        q_img = QImage(rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)

        # Scale to fit while preserving aspect ratio
        pixmap = QPixmap.fromImage(q_img)
        scaled_pixmap = pixmap.scaled(
            self.size(), 
            Qt.AspectRatioMode.KeepAspectRatio, 
            Qt.TransformationMode.SmoothTransformation
        )

        self.setPixmap(scaled_pixmap)

    def resizeEvent(self, event) -> None:
        """Handle resize to rescale the current pixmap."""
        super().resizeEvent(event)
        # Re-scale logic if necessary. Currently, set_frame sets the scaled pixmap.
        # In a high-fps scenario, it's better to store the original QPixmap and scale it here.
