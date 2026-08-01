"""Video page for QR Transfer application."""

from PySide6.QtWidgets import QLabel

from app.ui.pages.base_page import BasePage
from app.ui.theme import Colors


class VideoPage(BasePage):
    """Video page - Transfer files as video."""
    
    def __init__(self):
        """Initialize the video page."""
        super().__init__(title="Video Transfer", description="Generate or decode QR video")
        
        self.init_ui()
    
    def init_ui(self) -> None:
        """Initialize UI components."""
        # Placeholder UI
        info_label = QLabel("Video Transfer page - Coming in Phase 6 (Video Generator)")
        info_label.setStyleSheet(f"""
            font-size: 14px;
            color: {Colors.TEXT_SECONDARY.value};
        """)
        self.add_widget(info_label)
        
        # Features list
        features_text = """
        Phase 6 will include:
        • Video generation (MP4/AVI)
        • Customizable FPS and resolution
        • Metadata frames
        • Progress tracking
        
        Phase 7 will include:
        • Video decoding
        • QR extraction
        • File reconstruction
        """
        
        features_label = QLabel(features_text)
        features_label.setWordWrap(True)
        features_label.setStyleSheet(f"""
            font-size: 13px;
            color: {Colors.TEXT_SECONDARY.value};
            line-height: 1.6;
        """)
        self.add_widget(features_label)
