"""
Main window for QR Transfer application.

Handles window setup, navigation between pages, and overall application layout.
"""

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from app.config import ApplicationConfig, get_config
from app.logger import get_logger
from app.ui.pages.home import HomePage
from app.ui.pages.sender import SenderPage
from app.ui.pages.receiver import ReceiverPage
from app.ui.pages.video import VideoPage
from app.ui.pages.studio import StudioPage
from app.ui.pages.simulator import SimulatorPage
from app.ui.pages.benchmark import BenchmarkPage
from app.ui.pages.settings_page import SettingsPage
from app.ui.pages.logs import LogsPage
from app.ui.pages.about import AboutPage
from app.ui.navigation import NavigationBar
from app.ui.theme import get_theme_stylesheet

logger = get_logger()


class MainWindow(QMainWindow):
    """
    Main application window.
    
    Manages page navigation, window state, and overall application layout.
    Follows single responsibility principle - only handles window management.
    """
    
    def __init__(self, config: Optional[ApplicationConfig] = None):
        """
        Initialize the main window.
        
        Args:
            config: Application configuration (uses global config if not provided)
        """
        super().__init__()
        
        self.config = config or get_config()
        
        logger.info(f"Initializing {self.config.app_name} v{self.config.app_version}")
        
        # Setup window properties
        self.setWindowTitle(f"{self.config.app_name} v{self.config.app_version}")
        self.setGeometry(100, 100, 1200, 800)
        self.setMinimumSize(800, 600)
        
        # Apply theme
        stylesheet = get_theme_stylesheet(self.config.theme.value)
        self.setStyleSheet(stylesheet)
        
        # Setup central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Create navigation bar
        self.navigation_bar = NavigationBar()
        self.navigation_bar.page_selected.connect(self.on_page_selected)
        layout.addWidget(self.navigation_bar)
        
        # Create stacked widget for pages
        self.stacked_widget = QStackedWidget()
        layout.addWidget(self.stacked_widget)
        
        # Initialize all pages
        self._init_pages()
        
        logger.info("Main window initialized successfully")
    
    def _init_pages(self) -> None:
        """Initialize all application pages."""
        logger.info("Initializing pages")
        
        # Create page instances
        self.pages = {
            "home": HomePage(),
            "sender": SenderPage(),
            "receiver": ReceiverPage(),
            "video": VideoPage(),
            "studio": StudioPage(),
            "simulator": SimulatorPage(),
            "benchmark": BenchmarkPage(),
            "settings": SettingsPage(),
            "logs": LogsPage(),
            "about": AboutPage(),
        }
        
        # Add pages to stacked widget
        for page_name, page_widget in self.pages.items():
            self.stacked_widget.addWidget(page_widget)
            logger.debug(f"Page added: {page_name}")
            
        # Connect home page signals
        if "home" in self.pages:
            self.pages["home"].request_navigate.connect(self.navigation_bar.select_page)
        
        # Start with home page
        self.show_page("home")
    
    def show_page(self, page_name: str) -> None:
        """
        Show a specific page.
        
        Args:
            page_name: Name of the page to show
        """
        if page_name in self.pages:
            index = list(self.pages.keys()).index(page_name)
            self.stacked_widget.setCurrentIndex(index)
            logger.info(f"Showing page: {page_name}")
        else:
            logger.warning(f"Page not found: {page_name}")
    
    def on_page_selected(self, page_name: str) -> None:
        """
        Handle page selection from navigation bar.
        
        Args:
            page_name: Name of selected page
        """
        self.show_page(page_name)
    
    def closeEvent(self, event) -> None:
        """
        Handle window close event.
        
        Args:
            event: Close event
        """
        logger.info("Closing main window")
        event.accept()
