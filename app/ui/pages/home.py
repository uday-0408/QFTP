"""Home page for QR Transfer application."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QHBoxLayout, QFrame, QPushButton
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from app.ui.pages.base_page import BasePage
from app.ui.theme import Colors


class HomePage(BasePage):
    """Home page - Welcome and quick access to main features."""
    
    request_navigate = Signal(str)
    
    def __init__(self):
        """Initialize the home page."""
        super().__init__(title="QR Transfer", description="Transfer files using QR codes")
        
        self.init_ui()
    
    def init_ui(self) -> None:
        """Initialize UI components."""
        # Remove the stretch that was added by BasePage
        self.main_layout.takeAt(self.main_layout.count() - 1)
        
        # Welcome section
        welcome_label = QLabel("Welcome to QR Transfer")
        welcome_label.setStyleSheet(f"""
            font-size: 32px;
            font-weight: bold;
            color: {Colors.PRIMARY.value};
            margin-bottom: 12px;
        """)
        self.main_layout.addWidget(welcome_label)
        
        subtitle_label = QLabel("Transfer any file using QR codes in three different ways")
        subtitle_label.setStyleSheet(f"""
            font-size: 16px;
            color: {Colors.TEXT_SECONDARY.value};
            margin-bottom: 32px;
        """)
        self.main_layout.addWidget(subtitle_label)
        
        # Transfer modes section
        modes_layout = QHBoxLayout()
        modes_layout.setSpacing(16)
        
        # Mode 1: Live Transfer
        self._create_mode_card(
            modes_layout,
            "Live Transfer",
            "📡",
            "Display QR codes continuously\nfor instant file transfer",
            "Best for: TVs, Projectors"
        )
        
        # Mode 2: Secure Transfer
        self._create_mode_card(
            modes_layout,
            "Secure Transfer",
            "🔒",
            "Stop-and-Wait protocol\nwith ACK verification",
            "Best for: Guaranteed delivery"
        )
        
        # Mode 3: Video Transfer
        self._create_mode_card(
            modes_layout,
            "Video Transfer",
            "🎬",
            "Generate MP4/AVI video\nfor easy sharing",
            "Best for: File distribution"
        )
        
        self.main_layout.addLayout(modes_layout)
        
        # Quick action buttons
        self.main_layout.addSpacing(32)
        
        actions_label = QLabel("Get Started")
        actions_label.setStyleSheet(f"""
            font-size: 20px;
            font-weight: bold;
            color: {Colors.TEXT_PRIMARY.value};
            margin-bottom: 16px;
        """)
        self.main_layout.addWidget(actions_label)
        
        # Quick action buttons layout
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(12)
        
        send_btn = QPushButton("Send File")
        send_btn.setMinimumHeight(40)
        send_btn.setStyleSheet(f"""
            QPushButton {{
                font-size: 14px;
                font-weight: bold;
                padding: 8px 24px;
            }}
        """)
        send_btn.clicked.connect(lambda: self.request_navigate.emit("sender"))
        buttons_layout.addWidget(send_btn)
        
        receive_btn = QPushButton("Receive File")
        receive_btn.setMinimumHeight(40)
        receive_btn.setProperty("secondary", True)
        receive_btn.setStyleSheet(f"""
            QPushButton {{
                font-size: 14px;
                font-weight: bold;
                padding: 8px 24px;
            }}
        """)
        receive_btn.clicked.connect(lambda: self.request_navigate.emit("receiver"))
        buttons_layout.addWidget(receive_btn)
        
        video_btn = QPushButton("Video Transfer")
        video_btn.setMinimumHeight(40)
        video_btn.setProperty("secondary", True)
        video_btn.setStyleSheet(receive_btn.styleSheet())
        video_btn.clicked.connect(lambda: self.request_navigate.emit("video"))
        buttons_layout.addWidget(video_btn)
        
        buttons_layout.addStretch()
        self.main_layout.addLayout(buttons_layout)
        
        # Add stretch at the end
        self.main_layout.addStretch()
    
    def _create_mode_card(self, parent_layout, title: str, emoji: str, description: str, use_case: str) -> None:
        """
        Create a mode card.
        
        Args:
            parent_layout: Parent layout to add card to
            title: Card title
            emoji: Emoji icon
            description: Card description
            use_case: Use case text
        """
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.SURFACE_DARK.value};
                border: 1px solid {Colors.BORDER.value};
                border-radius: 12px;
                padding: 20px;
            }}
            QFrame:hover {{
                border: 1px solid {Colors.PRIMARY.value};
                background-color: {Colors.SURFACE_LIGHT.value};
            }}
        """)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(8)
        
        # Emoji and title
        header_layout = QHBoxLayout()
        emoji_label = QLabel(emoji)
        emoji_label.setStyleSheet("font-size: 32px;")
        header_layout.addWidget(emoji_label)
        
        title_label = QLabel(title)
        title_label.setStyleSheet(f"""
            font-size: 16px;
            font-weight: bold;
            color: {Colors.TEXT_PRIMARY.value};
        """)
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Description
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet(f"""
            font-size: 13px;
            color: {Colors.TEXT_SECONDARY.value};
            line-height: 1.4;
        """)
        layout.addWidget(desc_label)
        
        # Use case
        usecase_label = QLabel(use_case)
        usecase_label.setStyleSheet(f"""
            font-size: 12px;
            color: {Colors.TEXT_MUTED.value};
            margin-top: 8px;
        """)
        layout.addWidget(usecase_label)
        
        parent_layout.addWidget(card)
