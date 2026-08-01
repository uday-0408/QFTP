"""Navigation bar component for QR Transfer application."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QWidget, QPushButton

from app.ui.theme import Colors, Metrics


class NavigationBar(QWidget):
    """
    Navigation bar for switching between pages.
    
    Provides buttons for all application pages and emits signals when pages are selected.
    """
    
    page_selected = Signal(str)  # Emits page name
    
    def __init__(self):
        """Initialize the navigation bar."""
        super().__init__()
        
        self.current_page = "home"
        self.init_ui()
    
    def init_ui(self) -> None:
        """Initialize UI components."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)
        
        # Define pages and their display names
        self.pages = {
            "home": "🏠 Home",
            "sender": "📤 Sender",
            "receiver": "📥 Receiver",
            "video": "🎬 Video",
            "studio": "🎨 Studio",
            "simulator": "🎮 Simulator",
            "benchmark": "⏱️ Benchmark",
            "settings": "⚙️ Settings",
            "logs": "📋 Logs",
            "about": "ℹ️ About",
        }
        
        # Create buttons for each page
        self.buttons = {}
        for page_name, display_name in self.pages.items():
            btn = QPushButton(display_name)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, name=page_name: self.select_page(name))
            
            # Make home button active by default
            if page_name == "home":
                btn.setProperty("active", True)
            
            layout.addWidget(btn)
            self.buttons[page_name] = btn
        
        layout.addStretch()
        
        self.setStyleSheet(self._get_stylesheet())
    
    def select_page(self, page_name: str) -> None:
        """
        Select a page and update button states.
        
        Args:
            page_name: Name of the page to select
        """
        # Update button states
        for name, btn in self.buttons.items():
            btn.setProperty("active", name == page_name)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        
        self.current_page = page_name
        self.page_selected.emit(page_name)
    
    def _get_stylesheet(self) -> str:
        """Get stylesheet for navigation bar."""
        return f"""
        NavigationBar {{
            background-color: #0D1117;
            border-bottom: 1px solid {Colors.BORDER.value};
        }}
        
        QPushButton {{
            background-color: transparent;
            color: {Colors.TEXT_SECONDARY.value};
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: bold;
            transition: all 0.3s ease;
        }}
        
        QPushButton:hover {{
            color: {Colors.TEXT_PRIMARY.value};
            background-color: {Colors.SURFACE_DARK.value};
        }}
        
        QPushButton[active="true"] {{
            color: {Colors.PRIMARY.value};
            background-color: {Colors.SURFACE_LIGHT.value};
            border-bottom: 2px solid {Colors.PRIMARY.value};
        }}
        """
