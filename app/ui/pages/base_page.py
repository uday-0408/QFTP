"""Base page class for all application pages."""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt

from app.ui.theme import Colors, Metrics


class BasePage(QWidget):
    """
    Base class for all application pages.
    
    Provides common layout, styling, and functionality for all pages.
    """
    
    def __init__(self, title: str = "", description: str = ""):
        """
        Initialize the base page.
        
        Args:
            title: Page title
            description: Page description
        """
        super().__init__()
        
        self.title = title
        self.description = description
        
        # Setup main layout
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(16, 16, 16, 16)
        self.main_layout.setSpacing(12)
        
        # Add title if provided
        if title:
            title_label = QLabel(title)
            title_label.setStyleSheet(f"""
                font-size: 24px;
                font-weight: bold;
                color: {Colors.TEXT_PRIMARY.value};
                margin-bottom: 8px;
            """)
            self.main_layout.addWidget(title_label)
        
        # Add description if provided
        if description:
            desc_label = QLabel(description)
            desc_label.setStyleSheet(f"""
                font-size: 13px;
                color: {Colors.TEXT_SECONDARY.value};
                margin-bottom: 16px;
            """)
            self.main_layout.addWidget(desc_label)
        
        # Add stretch to push content to top
        self.main_layout.addStretch()
    
    def add_widget(self, widget) -> None:
        """
        Add a widget to the page (before stretch).
        
        Args:
            widget: Widget to add
        """
        self.main_layout.insertWidget(self.main_layout.count() - 1, widget)
    
    def add_layout(self, layout) -> None:
        """
        Add a layout to the page (before stretch).
        
        Args:
            layout: Layout to add
        """
        self.main_layout.insertLayout(self.main_layout.count() - 1, layout)
    
    def clear_content(self) -> None:
        """Clear all widgets from the page."""
        while self.main_layout.count() > 1:
            widget = self.main_layout.takeAt(0).widget()
            if widget:
                widget.deleteLater()
