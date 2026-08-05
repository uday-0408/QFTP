"""Receiver page for QR Transfer application."""

import cv2
from pathlib import Path
from PySide6.QtWidgets import QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QFileDialog, QDialog, QComboBox
from PySide6.QtCore import Qt, QTimer

from app.ui.pages.base_page import BasePage
from app.ui.theme import Theme
from app.ui.widgets.qr_display import QRDisplay
from app.ui.widgets.live_stats_panel import LiveStatsPanel
from app.workers.live_receiver_worker import LiveReceiverWorker
from app.workers.secure_receiver_worker import SecureReceiverWorker
from app.ui.dialogs.metadata_preview import MetadataPreviewDialog


class ReceiverPage(BasePage):
    """Receiver page - Receive files via QR codes."""
    
    def __init__(self):
        """Initialize the receiver page."""
        super().__init__(title="Receive File", description="Scan QR codes to receive a file")
        self.output_dir: Path | None = None
        self.worker = None
        
        # Camera
        self.camera = None
        self.camera_timer = QTimer()
        self.camera_timer.timeout.connect(self.capture_frame)
        
        self.init_ui()
    
    def init_ui(self) -> None:
        """Initialize UI components."""
        # Top controls
        controls_layout = QHBoxLayout()
        
        self.btn_select_dir = QPushButton("Select Output Folder")
        self.btn_select_dir.clicked.connect(self.select_output_dir)
        self.btn_select_dir.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_PRIMARY};
                border: 1px solid {Theme.BORDER};
                padding: 8px 16px;
                border-radius: 4px;
            }}
            QPushButton:hover {{ background-color: {Theme.SURFACE_HOVER}; }}
        """)
        
        self.lbl_selected_dir = QLabel("No folder selected")
        self.lbl_selected_dir.setStyleSheet(f"color: {Theme.TEXT_SECONDARY};")
        
        self.lbl_status = QLabel("Status: Waiting to Start")
        self.lbl_status.setStyleSheet(f"color: {Theme.INFO}; font-style: italic; font-size: 12px;")
        
        info_layout = QVBoxLayout()
        info_layout.addWidget(self.lbl_selected_dir)
        info_layout.addWidget(self.lbl_status)
        
        from PySide6.QtWidgets import QSpinBox
        self.spin_fps = QSpinBox()
        self.spin_fps.setRange(1, 60)
        self.spin_fps.setValue(30)
        self.spin_fps.setSuffix(" FPS")
        self.spin_fps.setToolTip("Target camera read rate")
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
        self.combo_mode.setStyleSheet(f"""
            QComboBox {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_PRIMARY};
                border: 1px solid {Theme.BORDER};
                padding: 4px;
                border-radius: 4px;
            }}
        """)
        
        controls_layout.addWidget(self.btn_select_dir)
        controls_layout.addWidget(self.combo_mode)
        controls_layout.addWidget(self.spin_fps)
        controls_layout.addLayout(info_layout)
        controls_layout.addStretch()
        
        # Start/Cancel
        self.btn_start = QPushButton("Start Camera")
        self.btn_start.setEnabled(False)
        self.btn_start.clicked.connect(self.start_receiving)
        self.btn_start.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: white;
                border: none;
                padding: 8px 24px;
                border-radius: 4px;
                font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
            QPushButton:disabled {{ background-color: {Theme.SURFACE}; color: {Theme.TEXT_DISABLED}; }}
        """)
        
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel_receiving)
        self.btn_cancel.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {Theme.DANGER};
                border: 1px solid {Theme.DANGER};
                padding: 8px 24px;
                border-radius: 4px;
                font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {Theme.DANGER}22; }}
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

    def select_output_dir(self) -> None:
        dir_path = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if dir_path:
            self.output_dir = Path(dir_path)
            self.lbl_selected_dir.setText(str(self.output_dir))
            self.btn_start.setEnabled(True)

    def start_receiving(self) -> None:
        if not self.output_dir:
            return
            
        self.btn_select_dir.setEnabled(False)
        self.combo_mode.setEnabled(False)
        self.spin_fps.setEnabled(False)
        self.btn_start.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.lbl_selected_dir.setText("Initializing camera...")
        self.lbl_selected_dir.setStyleSheet(f"color: {Theme.TEXT_PRIMARY};")
        self.lbl_status.setText("Status: Starting...")
        
        # Open camera
        self.camera = cv2.VideoCapture(0)
        if not self.camera.isOpened():
            self.on_transfer_error("Could not open camera 0")
            return
            
        self.lbl_selected_dir.setText("Camera Active")
        self.lbl_status.setText("Status: Scanning...")
        self.lbl_status.setStyleSheet(f"color: {Theme.TEXT_PRIMARY}; font-style: italic; font-size: 12px;")
        
        mode = self.combo_mode.currentIndex()
        if mode == 0:
            self.worker = LiveReceiverWorker(output_dir=self.output_dir)
            self.worker.progress.connect(self.stats_panel.update_progress)
        else:
            self.worker = SecureReceiverWorker(output_dir=self.output_dir)
            self.worker.frame_ready.connect(self.qr_display.set_frame)
            self.worker.progress.connect(self.stats_panel.update_progress)
            
        self.worker.metadata_received.connect(self.on_metadata_received)
        self.worker.finished_success.connect(self.on_transfer_success)
        self.worker.finished_error.connect(self.on_transfer_error)
        
        self.worker.start()
        
        # Start capturing frames at selected FPS
        fps = int(self.spin_fps.value())
        interval = max(1, 1000 // fps)
        self.camera_timer.start(interval)

    def capture_frame(self) -> None:
        if self.camera and self.camera.isOpened():
            ret, frame = self.camera.read()
            if ret:
                if self.worker:
                    self.worker.push_frame(frame)
                    
                if not getattr(self, "worker", None) or not hasattr(self.worker, "metadata_received") or not hasattr(self.worker, "frame_ready"):
                    # We can show live feed
                    pass # just a check
                
                # Show mirrored feed for Live Mode
                if not hasattr(self, 'worker') or type(self.worker).__name__ != 'SecureReceiverWorker':
                    display_frame = cv2.flip(frame, 1)
                    
                    if not hasattr(self, 'detector'):
                        self.detector = cv2.QRCodeDetector()
                        
                    found_qr = False
                    try:
                        retval, points = self.detector.detect(display_frame)
                        if retval and points is not None:
                            found_qr = True
                            points = points[0].astype(int)
                            for i in range(len(points)):
                                pt1 = tuple(points[i])
                                pt2 = tuple(points[(i + 1) % len(points)])
                                cv2.line(display_frame, pt1, pt2, (0, 255, 0), 4)
                    except Exception:
                        pass
                        
                    if found_qr:
                        self.lbl_status.setText("Status: Decoding QR...")
                        self.lbl_status.setStyleSheet(f"color: {Theme.SUCCESS}; font-weight: bold; font-size: 12px;")
                    else:
                        self.lbl_status.setText("Status: Scanning...")
                        self.lbl_status.setStyleSheet(f"color: {Theme.TEXT_PRIMARY}; font-style: italic; font-size: 12px;")
                        
                    self.qr_display.set_frame(display_frame)

    def cancel_receiving(self) -> None:
        if self.worker:
            self.worker.cancel()
        self.cleanup_camera()
        self.reset_ui()
        self.lbl_selected_dir.setText("Transfer cancelled.")

    def on_metadata_received(self, metadata) -> None:
        dialog = MetadataPreviewDialog(metadata, self)
        if dialog.exec() == QDialog.DialogCode.Rejected:
            self.cancel_receiving()

    def on_transfer_success(self, output_file: Path) -> None:
        self.cleanup_camera()
        self.reset_ui()
        self.lbl_selected_dir.setText(f"Success! Saved to {output_file.name}")
        self.lbl_selected_dir.setStyleSheet(f"color: {Theme.SUCCESS}; font-weight: bold;")

    def on_transfer_error(self, err: str) -> None:
        self.cleanup_camera()
        self.reset_ui()
        self.lbl_selected_dir.setText(f"Error: {err}")
        self.lbl_selected_dir.setStyleSheet(f"color: {Theme.DANGER}; font-weight: bold;")

    def cleanup_camera(self) -> None:
        self.camera_timer.stop()
        if self.camera:
            self.camera.release()
            self.camera = None

    def reset_ui(self) -> None:
        self.btn_select_dir.setEnabled(True)
        self.combo_mode.setEnabled(True)
        self.spin_fps.setEnabled(True)
        self.btn_start.setEnabled(False)
        self.btn_cancel.setEnabled(False)
        self.worker = None
        self.lbl_status.setText("Status: Waiting to Start")
        self.lbl_status.setStyleSheet(f"color: {Theme.INFO}; font-style: italic; font-size: 12px;")

    def closeEvent(self, event) -> None:
        self.cleanup_camera()
        super().closeEvent(event)
