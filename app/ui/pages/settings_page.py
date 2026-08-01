"""Settings page for QR Transfer application."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QFormLayout, QSpinBox, QComboBox, QFrame, QPushButton

from app.ui.pages.base_page import BasePage
from app.ui.theme import Colors
from app.config import get_config


class SettingsPage(BasePage):
    """Settings page - Configure application parameters."""
    
    def __init__(self):
        """Initialize the settings page."""
        super().__init__(title="Settings", description="Configure application parameters")
        
        self.config = get_config()
        self.init_ui()
    
    def init_ui(self) -> None:
        """Initialize UI components."""
        # Transfer Mode Section
        mode_frame = QFrame()
        mode_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.SURFACE_DARK.value};
                border: 1px solid {Colors.BORDER.value};
                border-radius: 8px;
                padding: 16px;
            }}
        """)
        
        mode_layout = QFormLayout(mode_frame)
        
        mode_label = QLabel("Transfer Mode")
        mode_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY.value};")
        
        mode_combo = QComboBox()
        mode_combo.addItems(["Live", "Secure", "Video"])
        mode_combo.setCurrentText(self.config.transfer_mode.value.capitalize())
        mode_layout.addRow(mode_label, mode_combo)
        
        chunk_label = QLabel("Chunk Size (bytes)")
        chunk_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY.value};")
        
        chunk_spin = QSpinBox()
        chunk_spin.setMinimum(256)
        chunk_spin.setMaximum(65536)
        chunk_spin.setValue(self.config.chunk_size)
        chunk_layout = QVBoxLayout()
        chunk_layout.addWidget(chunk_spin)
        mode_layout.addRow(chunk_label, chunk_spin)
        
        self.add_widget(mode_frame)
        
        # QR Settings Section
        qr_frame = QFrame()
        qr_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.SURFACE_DARK.value};
                border: 1px solid {Colors.BORDER.value};
                border-radius: 8px;
                padding: 16px;
                margin-top: 12px;
            }}
        """)
        
        qr_layout = QFormLayout(qr_frame)
        
        qr_title = QLabel("QR Code Settings")
        qr_title.setStyleSheet(f"""
            color: {Colors.TEXT_PRIMARY.value};
            font-weight: bold;
        """)
        qr_layout.addRow(qr_title, QLabel())
        
        version_label = QLabel("QR Version")
        version_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY.value};")
        
        version_spin = QSpinBox()
        version_spin.setMinimum(1)
        version_spin.setMaximum(40)
        version_spin.setValue(self.config.qr.version)
        qr_layout.addRow(version_label, version_spin)
        
        ec_label = QLabel("Error Correction")
        ec_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY.value};")
        
        ec_combo = QComboBox()
        ec_combo.addItems(["L", "M", "Q", "H"])
        ec_combo.setCurrentText(self.config.qr.error_correction.value)
        qr_layout.addRow(ec_label, ec_combo)
        
        self.add_widget(qr_frame)
        
        # Info text
        info_label = QLabel("Note: Full settings implementation coming in Phase 1")
        info_label.setStyleSheet(f"""
            font-size: 12px;
            color: {Colors.TEXT_MUTED.value};
            margin-top: 24px;
        """)
        self.add_widget(info_label)
