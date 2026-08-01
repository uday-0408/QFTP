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
        
        self.lbl_est_time = QLabel("")
        self.lbl_est_time.setStyleSheet(f"color: {Theme.INFO}; font-style: italic; font-size: 12px;")
        
        file_info_layout = QVBoxLayout()
        file_info_layout.addWidget(self.lbl_selected)
        file_info_layout.addWidget(self.lbl_est_time)
        
        from PySide6.QtWidgets import QSpinBox
        self.spin_fps = QSpinBox()
        self.spin_fps.setRange(1, 60)
        self.spin_fps.setValue(10)
        self.spin_fps.setSuffix(" FPS")
        self.spin_fps.setToolTip("Frames per second")
        self.spin_fps.valueChanged.connect(self.update_estimated_time)
        self.spin_fps.setStyleSheet(f"""
            QSpinBox {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_PRIMARY};
                border: 1px solid {Theme.BORDER};
                padding: 4px;
                border-radius: 4px;
            }}
        """)
        
        self.combo_mode = QComboBox()
        self.combo_mode.addItems(["Live Mode (UDP)", "Secure Mode (Stop & Wait)"])
        self.combo_mode.currentIndexChanged.connect(self.update_estimated_time)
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
        controls_layout.addWidget(self.spin_fps)
        controls_layout.addLayout(file_info_layout)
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
            self.update_estimated_time()
            
    def select_folder(self) -> None:
        dir_path = QFileDialog.getExistingDirectory(self, "Select Folder to Send")
        if dir_path:
            self.selected_file = Path(dir_path)
            self.is_folder = True
            self.lbl_selected.setText(f"[Folder] {self.selected_file.name}")
            self.btn_start.setEnabled(True)
            self.update_estimated_time()

    def update_estimated_time(self) -> None:
        if not hasattr(self, 'selected_file') or not self.selected_file:
            self.lbl_est_time.setText("")
            return
            
        try:
            if self.is_folder:
                total_bytes = sum(f.stat().st_size for f in self.selected_file.glob('**/*') if f.is_file())
            else:
                total_bytes = self.selected_file.stat().st_size
                
            from app.config import get_config
            config = get_config()
            chunk_size = config.chunk_size
            total_chunks = total_bytes / chunk_size if chunk_size > 0 else 0
            
            mode = self.combo_mode.currentIndex()
            # 0: Live Mode, 1: Secure Mode
            fps = float(self.spin_fps.value())
            if mode == 0:
                est_seconds = total_chunks / (fps * 0.8) # 80% throughput
            else:
                est_seconds = total_chunks * 0.2 # 200ms per chunk round trip
                
            if est_seconds < 60:
                self.lbl_est_time.setText(f"Est. Time: ~{int(est_seconds)}s")
            else:
                mins = int(est_seconds // 60)
                secs = int(est_seconds % 60)
                self.lbl_est_time.setText(f"Est. Time: ~{mins}m {secs}s")
        except Exception as e:
            self.lbl_est_time.setText("Est. Time: Unknown")

    def start_transfer(self) -> None:
        if not self.selected_file:
            return
            
        self.btn_select.setEnabled(False)
        self.btn_select_folder.setEnabled(False)
        self.combo_mode.setEnabled(False)
        self.spin_fps.setEnabled(False)
        self.btn_start.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        
        mode = self.combo_mode.currentIndex()
        fps = float(self.spin_fps.value())
        if mode == 0:
            self.worker = LiveSenderWorker(file_path=self.selected_file, fps=fps, is_folder=self.is_folder)
        else:
            self.worker = SecureSenderWorker(file_path=self.selected_file, fps=fps, is_folder=self.is_folder)
            
        import time
        self._transfer_start_time = time.time()
        
        self.worker.frame_ready.connect(self.qr_display.set_frame)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished_success.connect(self.on_transfer_success)
        self.worker.finished_error.connect(self.on_transfer_error)
        
        self.worker.start()

    def on_progress(self, current: int, total: int) -> None:
        import time
        if not hasattr(self, '_transfer_start_time'):
            self._transfer_start_time = time.time()
            
        self.stats_panel.update_progress(current, total)
        
        elapsed = time.time() - self._transfer_start_time
        if elapsed > 0:
            from app.config import get_config
            chunk_size = get_config().chunk_size
            
            packets_per_sec = current / elapsed
            bytes_per_sec = packets_per_sec * chunk_size
            speed_kbps = bytes_per_sec / 1024.0
            
            self.stats_panel.update_speed(speed_kbps)
            
            if packets_per_sec > 0:
                packets_remaining = total - current
                time_remaining = packets_remaining / packets_per_sec
                self.stats_panel.update_time_remaining(time_remaining)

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
        self.spin_fps.setEnabled(True)
        self.btn_start.setEnabled(False)
        self.btn_cancel.setEnabled(False)
        self.selected_file = None
        self.is_folder = False
        self.worker = None
