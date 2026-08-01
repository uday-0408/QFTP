"""StatCard widget for displaying key metrics."""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt

from app.ui.theme import Theme


class StatCard(QWidget):
    """
    A simple card displaying a title and a value (e.g., speed, time remaining).
    """

    def __init__(self, title: str, initial_value: str = "-", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.title = title
        self._setup_ui()
        self.set_value(initial_value)

    def _setup_ui(self) -> None:
        self.setAttribute(Qt.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(4)

        self.setStyleSheet(f"""
            StatCard {{
                background-color: {Theme.SURFACE};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
            }}
        """)

        self.title_label = QLabel(self.title)
        self.title_label.setStyleSheet(f"color: {Theme.TEXT_SECONDARY}; font-size: 12px; font-weight: bold;")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.value_label = QLabel()
        self.value_label.setStyleSheet(f"color: {Theme.TEXT_PRIMARY}; font-size: 20px; font-weight: bold;")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)

    def set_value(self, value: str) -> None:
        """Update the displayed value."""
        self.value_label.setText(value)
