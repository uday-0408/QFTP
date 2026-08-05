"""About page for QR Transfer application."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QFrame
from PySide6.QtCore import Qt

from app.ui.pages.base_page import BasePage
from app.ui.theme import Colors
from app.config import get_config


class AboutPage(BasePage):
    """About page - Application information."""
    
    def __init__(self):
        """Initialize the about page."""
        super().__init__()
        
        self.config = get_config()
        self.init_ui()
    
    def init_ui(self) -> None:
        """Initialize UI components."""
        # Remove stretch
        self.main_layout.takeAt(self.main_layout.count() - 1)
        
        # App info card
        info_card = QFrame()
        info_card.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.SURFACE_DARK.value};
                border: 1px solid {Colors.BORDER.value};
                border-radius: 8px;
                padding: 24px;
            }}
        """)
        
        info_layout = QVBoxLayout(info_card)
        info_layout.setSpacing(12)
        
        # App name and version
        app_name_label = QLabel(self.config.app_name)
        app_name_label.setStyleSheet(f"""
            font-size: 32px;
            font-weight: bold;
            color: {Colors.PRIMARY.value};
        """)
        info_layout.addWidget(app_name_label)
        
        version_label = QLabel(f"Version {self.config.app_version}")
        version_label.setStyleSheet(f"""
            font-size: 14px;
            color: {Colors.TEXT_SECONDARY.value};
        """)
        info_layout.addWidget(version_label)
        
        # Description
        desc_label = QLabel("Transfer any file using QR codes")
        desc_label.setStyleSheet(f"""
            font-size: 14px;
            color: {Colors.TEXT_SECONDARY.value};
            margin-top: 12px;
        """)
        info_layout.addWidget(desc_label)
        
        # Features
        features_title = QLabel("Features")
        features_title.setStyleSheet(f"""
            font-size: 16px;
            font-weight: bold;
            color: {Colors.TEXT_PRIMARY.value};
            margin-top: 24px;
        """)
        info_layout.addWidget(features_title)
        
        features_text = """
        • Three transfer modes (Live, Secure, Video)
        • Modern, responsive UI with dark theme
        • Support for any file type
        • Automatic error correction
        • Video generation and playback
        • Configurable transfer parameters
        • Comprehensive logging
        """
        
        features_label = QLabel(features_text)
        features_label.setWordWrap(True)
        features_label.setStyleSheet(f"""
            font-size: 13px;
            color: {Colors.TEXT_SECONDARY.value};
            line-height: 1.6;
        """)
        info_layout.addWidget(features_label)
        
        # Technology stack
        tech_title = QLabel("Technology Stack")
        tech_title.setStyleSheet(f"""
            font-size: 16px;
            font-weight: bold;
            color: {Colors.TEXT_PRIMARY.value};
            margin-top: 24px;
        """)
        info_layout.addWidget(tech_title)
        
        tech_text = """
        Backend: Python 3.12+
        UI Framework: PySide6 (Qt for Python)
        Libraries: OpenCV, Segno, pyzbar, NumPy, Pillow, Loguru
        """
        
        tech_label = QLabel(tech_text)
        tech_label.setWordWrap(True)
        tech_label.setStyleSheet(f"""
            font-size: 13px;
            color: {Colors.TEXT_SECONDARY.value};
            line-height: 1.6;
        """)
        info_layout.addWidget(tech_label)
        
        # Copyright
        copyright_label = QLabel("© 2024 QR Transfer. All rights reserved.")
        copyright_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        copyright_label.setStyleSheet(f"""
            font-size: 11px;
            color: {Colors.TEXT_MUTED.value};
            margin-top: 32px;
        """)
        info_layout.addWidget(copyright_label)
        
        self.main_layout.addWidget(info_card)
        self.main_layout.addStretch()
