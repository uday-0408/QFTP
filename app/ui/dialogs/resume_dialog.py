"""ResumeDialog to prompt user to resume an interrupted transfer."""

from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt

from app.ui.theme import Theme


class ResumeDialog(QDialog):
    """
    Dialog asking if the user wants to resume an incomplete transfer.
    """

    def __init__(self, filename: str, packets_received: int, total_packets: int, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Resume Transfer")
        self.setStyleSheet(f"background-color: {Theme.BACKGROUND};")
        
        layout = QVBoxLayout(self)
        
        lbl = QLabel(f"Incomplete transfer found for <b>{filename}</b>.")
        lbl.setStyleSheet(f"color: {Theme.TEXT_PRIMARY};")
        layout.addWidget(lbl)
        
        progress = QLabel(f"Received {packets_received} of {total_packets} packets.")
        progress.setStyleSheet(f"color: {Theme.TEXT_SECONDARY};")
        layout.addWidget(progress)
        
        q = QLabel("Would you like to resume this transfer?")
        q.setStyleSheet(f"color: {Theme.TEXT_PRIMARY}; font-weight: bold;")
        layout.addWidget(q)
        
        btns = QHBoxLayout()
        self.btn_no = QPushButton("Start Fresh")
        self.btn_no.clicked.connect(self.reject)
        self.btn_yes = QPushButton("Resume")
        self.btn_yes.clicked.connect(self.accept)
        
        btns.addWidget(self.btn_no)
        btns.addWidget(self.btn_yes)
        layout.addLayout(btns)
