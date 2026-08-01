"""ProgressCard widget for displaying transfer progress."""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar, QHBoxLayout
from PySide6.QtCore import Qt

from app.ui.theme import Theme


class ProgressCard(QWidget):
    """
    Card displaying a progress bar, percentage, and packet count.
    """

    def __init__(self, parent: QWidget | None = None, title: str = "Transfer Progress") -> None:
        super().__init__(parent)
        self._title = title
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setAttribute(Qt.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        self.setStyleSheet(f"""
            ProgressCard {{
                background-color: {Theme.SURFACE};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
            }}
        """)

        # Top row: title and percentage
        top_layout = QHBoxLayout()
        self.title_label = QLabel(self._title)
        self.title_label.setStyleSheet(f"color: {Theme.TEXT_SECONDARY}; font-weight: bold;")
        
        self.pct_label = QLabel("0%")
        self.pct_label.setStyleSheet(f"color: {Theme.PRIMARY}; font-weight: bold;")
        
        top_layout.addWidget(self.title_label)
        top_layout.addStretch()
        top_layout.addWidget(self.pct_label)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {Theme.BACKGROUND};
                border-radius: 4px;
            }}
            QProgressBar::chunk {{
                background-color: {Theme.PRIMARY};
                border-radius: 4px;
            }}
        """)

        # Bottom row: packet counts
        self.packet_label = QLabel("0 / 0 packets")
        self.packet_label.setStyleSheet(f"color: {Theme.TEXT_SECONDARY}; font-size: 11px;")
        self.packet_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addLayout(top_layout)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.packet_label)

    def update_progress(self, current: int, total: int) -> None:
        """Update the progress bar and labels."""
        if total > 0:
            pct = int((current / total) * 100)
            self.progress_bar.setValue(pct)
            self.pct_label.setText(f"{pct}%")
        else:
            self.progress_bar.setValue(0)
            self.pct_label.setText("0%")
            
        self.packet_label.setText(f"{current} / {total} packets")
