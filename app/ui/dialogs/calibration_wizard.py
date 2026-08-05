"""CalibrationWizard dialog for camera framing and testing."""

from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt

from app.ui.theme import Theme
from app.ui.widgets.qr_display import QRDisplay


class CalibrationWizard(QDialog):
    """
    Wizard to help users position their camera and test read rates.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Camera Calibration")
        self.setMinimumSize(500, 400)
        self.setStyleSheet(f"background-color: {Theme.BACKGROUND};")
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        title = QLabel("Position Camera")
        title.setStyleSheet(f"color: {Theme.TEXT_PRIMARY}; font-size: 18px; font-weight: bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        instr = QLabel("Align the camera so the QR code fills the screen clearly.")
        instr.setStyleSheet(f"color: {Theme.TEXT_SECONDARY};")
        instr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(instr)

        self.display = QRDisplay()
        layout.addWidget(self.display)

        # Status text
        self.status_label = QLabel("Read Rate: N/A")
        self.status_label.setStyleSheet(f"color: {Theme.PRIMARY}; font-weight: bold;")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        btn_layout = QHBoxLayout()
        self.btn_done = QPushButton("Done")
        self.btn_done.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }}
            QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
        """)
        self.btn_done.clicked.connect(self.accept)
        
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_done)
        
        layout.addLayout(btn_layout)

    def update_frame(self, frame) -> None:
        """Update the camera feed."""
        self.display.set_frame(frame)

    def update_status(self, text: str) -> None:
        self.status_label.setText(text)
