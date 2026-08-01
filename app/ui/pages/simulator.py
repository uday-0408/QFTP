"""Simulator page for QR Transfer."""

from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QFileDialog, QScrollArea, QComboBox, QSpinBox
)
from PySide6.QtCore import Qt

from app.ui.pages.base_page import BasePage
from app.ui.theme import Theme
from app.ui.widgets.qr_display import QRDisplay
from app.workers.simulator_worker import SimulatorWorker
from app.core.compressor import CompressionMethod


class SimulatorPage(BasePage):
    """Page to visualize the transfer process."""
    
    def __init__(self):
        super().__init__(title="Transfer Simulator", description="Visualize chunking, encoding, and decoding step-by-step")
        self.worker = None
        self.source_file = None
        self.init_ui()
        
    def init_ui(self):
        layout = QHBoxLayout()
        
        # Left side - Controls and Log
        left_layout = QVBoxLayout()
        
        # Controls
        controls = QHBoxLayout()
        self.btn_select = QPushButton("Select File")
        self.btn_select.clicked.connect(self.select_file)
        
        self.lbl_file = QLabel("No file selected")
        
        self.combo_comp = QComboBox()
        self.combo_comp.addItems(["No Compression", "Zstandard", "LZ4"])
        
        self.spin_chunk = QSpinBox()
        self.spin_chunk.setRange(50, 2500)
        self.spin_chunk.setValue(150)
        self.spin_chunk.setSuffix(" bytes")
        
        controls.addWidget(self.btn_select)
        controls.addWidget(self.lbl_file)
        controls.addWidget(QLabel("Compression:"))
        controls.addWidget(self.combo_comp)
        controls.addWidget(QLabel("Chunk:"))
        controls.addWidget(self.spin_chunk)
        controls.addStretch()
        
        self.btn_run = QPushButton("Run Simulation")
        self.btn_run.setEnabled(False)
        self.btn_run.clicked.connect(self.run_sim)
        
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel_sim)
        
        for btn in [self.btn_select, self.combo_comp, self.spin_chunk]:
            btn.setStyleSheet(f"background-color: {Theme.SURFACE}; color: {Theme.TEXT_PRIMARY}; border: 1px solid {Theme.BORDER}; padding: 4px; border-radius: 4px;")
            
        self.btn_run.setStyleSheet(f"background-color: {Theme.PRIMARY}; color: white; padding: 4px 16px; border-radius: 4px; font-weight: bold;")
        self.btn_cancel.setStyleSheet(f"color: {Theme.DANGER}; border: 1px solid {Theme.DANGER}; padding: 4px 16px; border-radius: 4px; font-weight: bold;")
        
        controls.addWidget(self.btn_run)
        controls.addWidget(self.btn_cancel)
        
        left_layout.addLayout(controls)
        
        # Log
        self.log_area = QScrollArea()
        self.log_area.setWidgetResizable(True)
        self.log_widget = QWidget()
        self.log_layout = QVBoxLayout(self.log_widget)
        self.log_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.log_area.setWidget(self.log_widget)
        self.log_area.setStyleSheet(f"background-color: {Theme.BACKGROUND}; border: 1px solid {Theme.BORDER};")
        
        left_layout.addWidget(self.log_area)
        layout.addLayout(left_layout, stretch=2)
        
        # Right side - QR display
        self.qr_display = QRDisplay()
        layout.addWidget(self.qr_display, stretch=1)
        
        self.add_layout(layout)
        
    def select_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select File to Simulate")
        if path:
            self.source_file = Path(path)
            self.lbl_file.setText(self.source_file.name)
            self.btn_run.setEnabled(True)
            
    def run_sim(self):
        # Clear log
        while self.log_layout.count():
            item = self.log_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
                
        self.btn_run.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        
        comp_map = {0: CompressionMethod.NONE, 1: CompressionMethod.ZSTD, 2: CompressionMethod.LZ4}
        comp = comp_map[self.combo_comp.currentIndex()]
        
        self.worker = SimulatorWorker(
            file_path=self.source_file,
            chunk_size=self.spin_chunk.value(),
            compression=comp
        )
        self.worker.event_emitted.connect(self.on_event)
        self.worker.finished_success.connect(self.on_success)
        self.worker.finished_error.connect(self.on_error)
        self.worker.start()
        
    def on_event(self, event):
        lbl = QLabel(f"[{event.step.upper()}] {event.message}")
        color = Theme.TEXT_PRIMARY
        if event.step == "error": color = Theme.DANGER
        elif event.step == "encode": color = Theme.INFO
        elif event.step == "decode": color = Theme.SUCCESS
        
        lbl.setStyleSheet(f"color: {color}; font-family: monospace;")
        self.log_layout.addWidget(lbl)
        
        # Auto scroll
        scrollbar = self.log_area.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        
        if event.frame is not None:
            self.qr_display.set_frame(event.frame)
            
    def cancel_sim(self):
        if self.worker:
            self.worker.cancel()
        self.btn_run.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        
    def on_success(self):
        self.btn_run.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        self.on_event(type('Event', (), {'step': 'info', 'message': 'Simulation completed successfully.', 'frame': None}))
        
    def on_error(self, err):
        self.btn_run.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        self.on_event(type('Event', (), {'step': 'error', 'message': f'Simulation failed: {err}', 'frame': None}))
