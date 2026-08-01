"""Settings page for QR Transfer application."""

from PySide6.QtWidgets import (
    QLabel, QVBoxLayout, QFormLayout, QSpinBox, QComboBox, QFrame,
    QHBoxLayout, QWidget
)

from app.ui.pages.base_page import BasePage
from app.ui.theme import Theme
from app.config import get_config
from app.config.settings import TransferMode, Theme as AppTheme, QRErrorCorrection


class SettingsPage(BasePage):
    """Settings page - Configure application parameters."""
    
    def __init__(self):
        super().__init__(title="Settings", description="Configure application parameters")
        
        self.config = get_config()
        self.init_ui()
    
    def init_ui(self) -> None:
        """Initialize UI components."""
        # Main Layout
        layout = QVBoxLayout()
        
        # 1. General Settings
        gen_frame = self._create_section("General Settings")
        gen_layout = QFormLayout(gen_frame)
        
        self.mode_combo = QComboBox()
        self.mode_combo.addItems([m.value.capitalize() for m in TransferMode])
        self.mode_combo.setCurrentText(self.config.transfer_mode.value.capitalize())
        self.mode_combo.currentTextChanged.connect(self._on_mode_changed)
        gen_layout.addRow("Default Transfer Mode", self.mode_combo)
        
        self.chunk_spin = QSpinBox()
        self.chunk_spin.setRange(256, 65536)
        self.chunk_spin.setSingleStep(128)
        self.chunk_spin.setValue(self.config.chunk_size)
        self.chunk_spin.valueChanged.connect(self._on_chunk_changed)
        gen_layout.addRow("Chunk Size (bytes)", self.chunk_spin)
        
        self.camera_spin = QSpinBox()
        self.camera_spin.setRange(0, 10)
        self.camera_spin.setValue(self.config.camera_index)
        self.camera_spin.valueChanged.connect(self._on_camera_changed)
        gen_layout.addRow("Camera Index", self.camera_spin)
        
        self.theme_combo = QComboBox()
        self.theme_combo.addItems([t.value.capitalize() for t in AppTheme])
        self.theme_combo.setCurrentText(self.config.theme.value.capitalize())
        self.theme_combo.currentTextChanged.connect(self._on_theme_changed)
        gen_layout.addRow("UI Theme", self.theme_combo)
        
        layout.addWidget(gen_frame)
        
        # 2. QR Code Settings
        qr_frame = self._create_section("QR Code Settings")
        qr_layout = QFormLayout(qr_frame)
        
        self.version_spin = QSpinBox()
        self.version_spin.setRange(1, 40)
        self.version_spin.setValue(self.config.qr.version or 10)
        self.version_spin.valueChanged.connect(self._on_version_changed)
        qr_layout.addRow("QR Version", self.version_spin)
        
        self.ec_combo = QComboBox()
        self.ec_combo.addItems([ec.value for ec in QRErrorCorrection])
        self.ec_combo.setCurrentText(self.config.qr.error_correction.value)
        self.ec_combo.currentTextChanged.connect(self._on_ec_changed)
        qr_layout.addRow("Error Correction", self.ec_combo)
        
        layout.addWidget(qr_frame)
        
        # 3. Video Settings
        video_frame = self._create_section("Video Transfer Settings")
        vid_layout = QFormLayout(video_frame)
        
        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(1, 60)
        self.fps_spin.setValue(int(self.config.video.fps))
        self.fps_spin.valueChanged.connect(self._on_fps_changed)
        vid_layout.addRow("Video FPS", self.fps_spin)
        
        layout.addWidget(video_frame)
        
        layout.addStretch()
        
        container = QWidget()
        container.setLayout(layout)
        self.add_widget(container)

    def _create_section(self, title: str) -> QFrame:
        """Create a styled frame section with a title."""
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Theme.SURFACE};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                padding: 16px;
                margin-top: 8px;
            }}
        """)
        return frame

    def _save(self):
        """Save settings automatically."""
        self.config.save()

    def _on_mode_changed(self, text: str):
        self.config.set_transfer_mode(TransferMode(text.lower()))
        self._save()

    def _on_chunk_changed(self, val: int):
        self.config.set_chunk_size(val)
        self._save()

    def _on_camera_changed(self, val: int):
        self.config.camera_index = val
        self._save()

    def _on_theme_changed(self, text: str):
        self.config.theme = AppTheme(text.lower())
        self._save()

    def _on_version_changed(self, val: int):
        self.config.qr.version = val
        self._save()

    def _on_ec_changed(self, text: str):
        self.config.qr.error_correction = QRErrorCorrection(text)
        self._save()
        
    def _on_fps_changed(self, val: int):
        self.config.video.fps = float(val)
        self._save()
