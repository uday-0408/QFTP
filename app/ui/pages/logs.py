"""Logs page for QR Transfer application."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QTextEdit, QTableWidget, QTableWidgetItem, QHeaderView,
    QTabWidget
)
from PySide6.QtCore import Qt

from app.ui.pages.base_page import BasePage
from app.ui.theme import Theme
from app.core.transfer_history import TransferHistoryDB


class LogsPage(BasePage):
    """Logs page - View application logs and transfer history."""
    
    def __init__(self):
        super().__init__(title="Logs & History", description="View application logs and transfer history")
        self.db = TransferHistoryDB()
        
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{ border: 1px solid {Theme.BORDER}; border-radius: 4px; }}
            QTabBar::tab {{ background: {Theme.SURFACE}; color: {Theme.TEXT_SECONDARY}; padding: 8px 16px; border-radius: 4px; margin: 2px; }}
            QTabBar::tab:selected {{ background: {Theme.PRIMARY}; color: white; }}
        """)
        
        self.init_history_tab()
        self.init_app_logs_tab()
        
        self.add_widget(self.tabs)
        
    def init_history_tab(self) -> None:
        """Initialize the transfer history tab."""
        self.history_widget = QWidget()
        layout = QVBoxLayout(self.history_widget)
        
        # Controls
        controls = QHBoxLayout()
        self.btn_refresh = QPushButton("Refresh History")
        self.btn_refresh.clicked.connect(self.load_history)
        self.btn_clear = QPushButton("Clear History")
        self.btn_clear.clicked.connect(self.clear_history)
        
        for btn in [self.btn_refresh, self.btn_clear]:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {Theme.SURFACE}; color: {Theme.TEXT_PRIMARY};
                    border: 1px solid {Theme.BORDER}; padding: 4px 16px; border-radius: 4px;
                }}
                QPushButton:hover {{ background-color: {Theme.SURFACE_HOVER}; }}
            """)
            controls.addWidget(btn)
        controls.addStretch()
        layout.addLayout(controls)
        
        # Table
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "Time", "File", "Direction", "Mode", "Size (bytes)", "Status", "Duration (s)"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet(f"""
            QTableWidget {{ background-color: {Theme.SURFACE}; color: {Theme.TEXT_PRIMARY}; border: 1px solid {Theme.BORDER}; }}
            QHeaderView::section {{ background-color: {Theme.BACKGROUND}; color: {Theme.TEXT_PRIMARY}; padding: 4px; border: 1px solid {Theme.BORDER}; }}
        """)
        layout.addWidget(self.table)
        
        self.tabs.addTab(self.history_widget, "Transfer History")
        self.load_history()
        
    def init_app_logs_tab(self) -> None:
        """Initialize the app logs tab."""
        self.logs_widget = QWidget()
        layout = QVBoxLayout(self.logs_widget)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet(f"""
            QTextEdit {{
                background-color: {Theme.BACKGROUND};
                color: {Theme.TEXT_PRIMARY};
                border: 1px solid {Theme.BORDER};
                border-radius: 4px;
                padding: 8px;
                font-family: 'Courier New';
                font-size: 11px;
            }}
        """)
        
        sample_log = """[INFO] Application Started\n[INFO] Logging initialized"""
        self.log_text.setPlainText(sample_log)
        layout.addWidget(self.log_text)
        
        self.tabs.addTab(self.logs_widget, "App Logs")
        
    def load_history(self) -> None:
        self.table.setRowCount(0)
        records = self.db.get_all()
        
        for record in records:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            self.table.setItem(row, 0, QTableWidgetItem(record.timestamp))
            self.table.setItem(row, 1, QTableWidgetItem(record.filename))
            
            dir_item = QTableWidgetItem(record.direction.upper())
            dir_item.setForeground(Qt.GlobalColor.cyan if record.direction == "send" else Qt.GlobalColor.magenta)
            self.table.setItem(row, 2, dir_item)
            
            self.table.setItem(row, 3, QTableWidgetItem(record.mode.upper()))
            self.table.setItem(row, 4, QTableWidgetItem(str(record.size_bytes)))
            
            status_item = QTableWidgetItem(record.status.upper())
            if record.status == "success":
                status_item.setForeground(Qt.GlobalColor.green)
            elif record.status == "failed":
                status_item.setForeground(Qt.GlobalColor.red)
                status_item.setToolTip(record.error_message)
            else:
                status_item.setForeground(Qt.GlobalColor.yellow)
            self.table.setItem(row, 5, status_item)
            
            self.table.setItem(row, 6, QTableWidgetItem(f"{record.duration_seconds:.2f}"))

    def clear_history(self) -> None:
        self.db.clear_history()
        self.load_history()
