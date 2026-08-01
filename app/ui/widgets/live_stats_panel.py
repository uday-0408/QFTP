"""LiveStatsPanel widget combining ProgressCard and StatCards."""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout

from app.ui.widgets.stat_card import StatCard
from app.ui.widgets.progress_card import ProgressCard


class LiveStatsPanel(QWidget):
    """
    Panel showing progress and live statistics (speed, time remaining) 
    during a transfer session.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        self.progress_card = ProgressCard()

        stats_layout = QHBoxLayout()
        self.speed_card = StatCard("Transfer Speed", "0 KB/s")
        self.time_card = StatCard("Time Remaining", "--:--")
        
        stats_layout.addWidget(self.speed_card)
        stats_layout.addWidget(self.time_card)

        layout.addWidget(self.progress_card)
        layout.addLayout(stats_layout)

    def update_progress(self, current: int, total: int) -> None:
        self.progress_card.update_progress(current, total)

    def update_speed(self, speed_kbps: float) -> None:
        if speed_kbps > 1024:
            self.speed_card.set_value(f"{speed_kbps/1024:.1f} MB/s")
        else:
            self.speed_card.set_value(f"{speed_kbps:.1f} KB/s")

    def update_time_remaining(self, seconds: float) -> None:
        if seconds < 0:
            self.time_card.set_value("--:--")
        else:
            mins, secs = divmod(int(seconds), 60)
            self.time_card.set_value(f"{mins:02d}:{secs:02d}")
