"""Benchmark page for QR Transfer."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QTableWidget, QTableWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt

from app.ui.pages.base_page import BasePage
from app.ui.theme import Theme
from app.ui.widgets.progress_card import ProgressCard
from app.workers.benchmark_worker import BenchmarkWorker


class BenchmarkPage(BasePage):
    """Page to run automated benchmarks."""
    
    def __init__(self):
        super().__init__(title="Benchmark Suite", description="Measure encoding and decoding performance")
        self.worker = None
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Controls
        controls = QHBoxLayout()
        self.btn_run = QPushButton("Run Full Suite")
        self.btn_run.clicked.connect(self.run_benchmark)
        self.btn_run.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY}; color: white; border: none; padding: 8px 24px; border-radius: 4px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
            QPushButton:disabled {{ background-color: {Theme.SURFACE}; color: {Theme.TEXT_DISABLED}; }}
        """)
        controls.addWidget(self.btn_run)
        
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel_benchmark)
        self.btn_cancel.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent; color: {Theme.DANGER}; border: 1px solid {Theme.DANGER}; padding: 8px 24px; border-radius: 4px; font-weight: bold;
            }}
            QPushButton:disabled {{ border-color: {Theme.BORDER}; color: {Theme.TEXT_DISABLED}; }}
        """)
        controls.addWidget(self.btn_cancel)
        controls.addStretch()
        
        layout.addLayout(controls)
        
        # Progress
        self.progress_card = ProgressCard(title="Benchmark Progress")
        layout.addWidget(self.progress_card)
        
        # Results table
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Payload (Bytes)", "Version", "EC Level", "Encode (ms)", "Decode (ms)", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet(f"""
            QTableWidget {{ background-color: {Theme.SURFACE}; color: {Theme.TEXT_PRIMARY}; border: 1px solid {Theme.BORDER}; }}
            QHeaderView::section {{ background-color: {Theme.BACKGROUND}; color: {Theme.TEXT_PRIMARY}; padding: 4px; border: 1px solid {Theme.BORDER}; }}
        """)
        layout.addWidget(self.table)
        
        self.add_layout(layout)
        
    def run_benchmark(self):
        self.table.setRowCount(0)
        self.btn_run.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        
        sizes = [50, 150, 250]
        versions = [None] # Auto only for faster testing in UI
        ec_levels = ["L", "M", "Q", "H"]
        
        self.worker = BenchmarkWorker(sizes, versions, ec_levels)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished_success.connect(self.on_success)
        self.worker.finished_error.connect(self.on_error)
        self.worker.start()
        
    def on_progress(self, curr, tot, result):
        self.progress_card.update_progress(curr, tot)
        
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(str(result.payload_size)))
        self.table.setItem(row, 1, QTableWidgetItem(str(result.qr_version if result.qr_version else "Auto")))
        self.table.setItem(row, 2, QTableWidgetItem(result.error_correction))
        self.table.setItem(row, 3, QTableWidgetItem(f"{result.encode_time_ms:.2f}"))
        self.table.setItem(row, 4, QTableWidgetItem(f"{result.decode_time_ms:.2f}"))
        
        status_item = QTableWidgetItem("Success" if result.success else f"Fail: {result.error_msg}")
        status_item.setForeground(Qt.GlobalColor.green if result.success else Qt.GlobalColor.red)
        self.table.setItem(row, 5, status_item)
        
        self.table.scrollToBottom()
        
    def cancel_benchmark(self):
        if self.worker:
            self.worker.cancel()
        self.btn_run.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        
    def on_success(self, results):
        self.btn_run.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        
    def on_error(self, err):
        self.btn_run.setEnabled(True)
        self.btn_cancel.setEnabled(False)
