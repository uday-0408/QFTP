"""Logs page for QR Transfer application."""

from PySide6.QtWidgets import QLabel, QTextEdit, QVBoxLayout, QHBoxLayout, QPushButton

from app.ui.pages.base_page import BasePage
from app.ui.theme import Colors


class LogsPage(BasePage):
    """Logs page - View application logs."""
    
    def __init__(self):
        """Initialize the logs page."""
        super().__init__(title="Logs", description="View application logs and events")
        
        self.init_ui()
    
    def init_ui(self) -> None:
        """Initialize UI components."""
        # Log display
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet(f"""
            QTextEdit {{
                background-color: {Colors.SURFACE_LIGHT.value};
                color: {Colors.TEXT_PRIMARY.value};
                border: 1px solid {Colors.BORDER.value};
                border-radius: 8px;
                padding: 8px;
                font-family: 'Courier New';
                font-size: 11px;
            }}
        """)
        
        # Sample log
        sample_log = """[INFO] Application Started
[INFO] Logging initialized - Level: INFO
[INFO] Main window initialized successfully
[INFO] Initializing pages
[DEBUG] Page added: home
[DEBUG] Page added: sender
[DEBUG] Page added: receiver
[DEBUG] Page added: video
[DEBUG] Page added: settings
[DEBUG] Page added: logs
[DEBUG] Page added: about
[INFO] Showing page: home

Ready for operation."""
        
        self.log_text.setPlainText(sample_log)
        
        self.add_widget(self.log_text)
        
        # Control buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(8)
        
        clear_btn = QPushButton("Clear Logs")
        clear_btn.setProperty("secondary", True)
        clear_btn.clicked.connect(self._clear_logs)
        button_layout.addWidget(clear_btn)
        
        export_btn = QPushButton("Export Logs")
        export_btn.setProperty("secondary", True)
        button_layout.addWidget(export_btn)
        
        button_layout.addStretch()
        
        self.add_widget(button_layout)
    
    def _clear_logs(self) -> None:
        """Clear the log display."""
        self.log_text.clear()
