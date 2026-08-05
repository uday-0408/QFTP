"""Fullscreen video/QR player."""

from typing import List
import numpy as np
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap

class FullscreenPlayer(QDialog):
    """
    Displays a sequence of frames in a borderless fullscreen window.
    Pressing Escape closes the window.
    """
    
    def __init__(self, frames: List[np.ndarray], fps: float = 10.0, parent=None):
        super().__init__(parent)
        self.frames = frames
        self.fps = fps
        self.current_idx = 0
        
        # Setup frameless fullscreen window
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.showFullScreen()
        self.setStyleSheet("background-color: black;")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.image_label)
        
        # Timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_frame)
        
    def showEvent(self, event):
        super().showEvent(event)
        if self.frames:
            self.display_frame(self.frames[0])
            self.timer.start(int(1000 / self.fps))
            
    def next_frame(self):
        if not self.frames:
            return
            
        self.current_idx = (self.current_idx + 1) % len(self.frames)
        self.display_frame(self.frames[self.current_idx])
        
    def display_frame(self, frame: np.ndarray):
        h, w, ch = frame.shape
        bytes_per_line = ch * w
        # frame is BGR (from OpenCV/QRGenerator), Qt needs RGB
        # Wait, if we use QImage.Format_BGR888 it works directly
        qimg = QImage(frame.data, w, h, bytes_per_line, QImage.Format.Format_BGR888)
        
        # Scale to fit screen
        screen = self.screen().geometry()
        pixmap = QPixmap.fromImage(qimg).scaled(
            screen.width(), screen.height(), 
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.image_label.setPixmap(pixmap)
        
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.timer.stop()
            self.accept()
        else:
            super().keyPressEvent(event)
