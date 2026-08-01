"""Sender page for QR Transfer application."""

from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QFileDialog, QMessageBox, QComboBox
)
from PySide6.QtCore import Qt

from app.ui.pages.base_page import BasePage
from app.ui.theme import Theme
from app.ui.widgets.qr_display import QRDisplay
from app.ui.widgets.live_stats_panel import LiveStatsPanel
from app.workers.live_sender_worker import LiveSenderWorker
from app.workers.secure_sender_worker import SecureSenderWorker


class SenderPage(BasePage):
    """Sender page - Send files via QR codes."""
    
    def __init__(self):
        """Initialize the sender page."""
        super().__init__(title="Send File", description="Transfer a file using QR codes")
        self.selected_file: Path | None = None
        self.is_folder: bool = False
        self.worker: LiveSenderWorker | None = None
        self.init_ui()
    
    def init_ui(self) -> None:
        """Initialize UI components."""
        # Main layout
        layout = QVBoxLayout()
        
        # Top controls
        controls_layout = QHBoxLayout()
        
        self.btn_select = QPushButton("Select File")
        self.btn_select.clicked.connect(self.select_file)
        self.btn_select.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_PRIMARY};
                border: 1px solid {Theme.BORDER};
                padding: 8px 16px;
                border-radius: 4px;
            }}
            QPushButton:hover {{ background-color: {Theme.SURFACE_HOVER}; }}
        """)
        
        self.btn_select_folder = QPushButton("Select Folder")
        self.btn_select_folder.clicked.connect(self.select_folder)
        self.btn_select_folder.setStyleSheet(self.btn_select.styleSheet())
        
        self.lbl_selected = QLabel("No file selected")
        self.lbl_selected.setStyleSheet(f"color: {Theme.TEXT_SECONDARY};")
        
        self.combo_mode = QComboBox()
        self.combo_mode.addItems(["Live Mode (UDP)", "Secure Mode (Stop & Wait)"])
        self.combo_mode.setStyleSheet(f"""
            QComboBox {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_PRIMARY};
                border: 1px solid {Theme.BORDER};
                padding: 4px;
                border-radius: 4px;
            }}
        """)
        
        controls_layout.addWidget(self.btn_select)
        controls_layout.addWidget(self.btn_select_folder)
        controls_layout.addWidget(self.combo_mode)
        controls_layout.addWidget(self.lbl_selected)
        controls_layout.addStretch()
        
        # Start/Cancel buttons
        self.btn_start = QPushButton("Start Transfer")
        self.btn_start.setEnabled(False)
        self.btn_start.clicked.connect(self.start_transfer)
        self.btn_start.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }}
            QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
            QPushButton:disabled {{ background-color: {Theme.BACKGROUND}; color: {Theme.TEXT_DISABLED}; }}
        """)
        
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel_transfer)
        self.btn_cancel.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.SURFACE};
                color: {Theme.DANGER};
                border: 1px solid {Theme.DANGER};
                padding: 8px 16px;
                border-radius: 4px;
            }}
            QPushButton:hover {{ background-color: #ffe6e6; }}
            QPushButton:disabled {{ border-color: {Theme.BORDER}; color: {Theme.TEXT_DISABLED}; }}
        """)
        
        controls_layout.addWidget(self.btn_cancel)
        controls_layout.addWidget(self.btn_start)
        
        self.add_layout(controls_layout)
        
        # QR Display
        self.qr_display = QRDisplay()
        self.add_widget(self.qr_display)
        
        # Stats panel
        self.stats_panel = LiveStatsPanel()
        self.add_widget(self.stats_panel)

    def select_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(self, "Select File to Send")
        if file_path:
            self.selected_file = Path(file_path)
            self.is_folder = False
            self.lbl_selected.setText(self.selected_file.name)
            self.btn_start.setEnabled(True)
            
    def select_folder(self) -> None:
        dir_path = QFileDialog.getExistingDirectory(self, "Select Folder to Send")
        if dir_path:
            self.selected_file = Path(dir_path)
            self.is_folder = True
            self.lbl_selected.setText(f"[Folder] {self.selected_file.name}")
            self.btn_start.setEnabled(True)

    def start_transfer(self) -> None:
        if not self.selected_file:
            return
            
        self.btn_select.setEnabled(False)
        self.btn_select_folder.setEnabled(False)
        self.combo_mode.setEnabled(False)
        self.btn_start.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        
        mode = self.combo_mode.currentIndex()
        if mode == 0:
            self.worker = LiveSenderWorker(file_path=self.selected_file, fps=10.0, is_folder=self.is_folder)
        else:
            self.worker = SecureSenderWorker(file_path=self.selected_file, fps=10.0, is_folder=self.is_folder)
            
        self.worker.frame_ready.connect(self.qr_display.set_frame)
        self.worker.progress.connect(self.stats_panel.update_progress)
        self.worker.finished_success.connect(self.on_transfer_success)
        self.worker.finished_error.connect(self.on_transfer_error)
        
        self.worker.start()

    def cancel_transfer(self) -> None:
        if self.worker:
            self.worker.cancel()
            self.btn_cancel.setEnabled(False)
            
    def on_transfer_success(self) -> None:
        self.reset_ui()
        self.lbl_selected.setText("Transfer Complete!")
        self.lbl_selected.setStyleSheet(f"color: {Theme.SUCCESS}; font-weight: bold;")

    def on_transfer_error(self, err: str) -> None:
        self.reset_ui()
        self.lbl_selected.setText(f"Error: {err}")
        self.lbl_selected.setStyleSheet(f"color: {Theme.DANGER}; font-weight: bold;")
        
    def reset_ui(self) -> None:
        self.btn_select.setEnabled(True)
        self.btn_select_folder.setEnabled(True)
        self.combo_mode.setEnabled(True)
        self.btn_start.setEnabled(False)
        self.btn_cancel.setEnabled(False)
        self.selected_file = None
        self.is_folder = False
        self.worker = None
