"""QR Studio page for QR Transfer application."""

from pathlib import Path
import numpy as np
import cv2
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QFileDialog, QTextEdit, QComboBox, QSpinBox
)
from PySide6.QtCore import Qt

from app.ui.pages.base_page import BasePage
from app.ui.theme import Theme
from app.ui.widgets.qr_display import QRDisplay
from app.core.qr_generator import QRGenerator
from app.ui.fullscreen_player import FullscreenPlayer


class StudioPage(BasePage):
    """QR Studio page - Create and customize single static QR codes."""
    
    def __init__(self):
        super().__init__(title="QR Studio", description="Create, preview, and export custom QR codes")
        self.current_frame: np.ndarray | None = None
        self.init_ui()
        
    def init_ui(self) -> None:
        layout = QHBoxLayout()
        
        # Left side - Controls
        controls_layout = QVBoxLayout()
        
        # Text input
        lbl_input = QLabel("Data Payload:")
        lbl_input.setStyleSheet(f"color: {Theme.TEXT_SECONDARY}; font-weight: bold;")
        controls_layout.addWidget(lbl_input)
        
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("Enter text or data here...")
        self.text_input.setFixedHeight(120)
        self.text_input.textChanged.connect(self.update_preview)
        self.text_input.setStyleSheet(f"""
            QTextEdit {{
                background-color: {Theme.SURFACE};
                color: {Theme.TEXT_PRIMARY};
                border: 1px solid {Theme.BORDER};
                border-radius: 4px;
                padding: 8px;
            }}
        """)
        controls_layout.addWidget(self.text_input)
        
        # Settings row
        settings_layout = QHBoxLayout()
        
        lbl_ec = QLabel("Error Correction:")
        self.combo_ec = QComboBox()
        self.combo_ec.addItems(["L (7%)", "M (15%)", "Q (25%)", "H (30%)"])
        self.combo_ec.setCurrentIndex(1) # M
        self.combo_ec.currentIndexChanged.connect(self.update_preview)
        
        lbl_version = QLabel("Version (1-40, 0=Auto):")
        self.spin_version = QSpinBox()
        self.spin_version.setRange(0, 40)
        self.spin_version.setValue(0)
        self.spin_version.valueChanged.connect(self.update_preview)
        
        for widget in [self.combo_ec, self.spin_version]:
            widget.setStyleSheet(f"""
                QWidget {{
                    background-color: {Theme.SURFACE};
                    color: {Theme.TEXT_PRIMARY};
                    border: 1px solid {Theme.BORDER};
                    border-radius: 4px;
                    padding: 4px;
                }}
            """)
            
        settings_layout.addWidget(lbl_ec)
        settings_layout.addWidget(self.combo_ec)
        settings_layout.addWidget(lbl_version)
        settings_layout.addWidget(self.spin_version)
        settings_layout.addStretch()
        
        controls_layout.addLayout(settings_layout)
        
        # Actions row
        actions_layout = QHBoxLayout()
        
        self.btn_export = QPushButton("Export PNG")
        self.btn_export.clicked.connect(self.export_png)
        self.btn_fullscreen = QPushButton("Fullscreen Preview")
        self.btn_fullscreen.clicked.connect(self.show_fullscreen)
        
        for btn in [self.btn_export, self.btn_fullscreen]:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {Theme.PRIMARY};
                    color: white;
                    border: none;
                    padding: 8px 16px;
                    border-radius: 4px;
                    font-weight: bold;
                }}
                QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
                QPushButton:disabled {{ background-color: {Theme.SURFACE}; color: {Theme.TEXT_DISABLED}; }}
            """)
            actions_layout.addWidget(btn)
            
        actions_layout.addStretch()
        controls_layout.addLayout(actions_layout)
        
        # Right side - Preview
        self.qr_display = QRDisplay()
        
        layout.addLayout(controls_layout, stretch=1)
        layout.addWidget(self.qr_display, stretch=1)
        
        self.add_layout(layout)
        self.update_preview()
        
    def update_preview(self) -> None:
        text = self.text_input.toPlainText().encode('utf-8')
        if not text:
            # Create dummy qr
            text = b"QR Studio Preview"
            
        ec_map = {0: 'L', 1: 'M', 2: 'Q', 3: 'H'}
        ec = ec_map[self.combo_ec.currentIndex()]
        
        version = self.spin_version.value()
        if version == 0:
            version = None
            
        gen = QRGenerator(box_size=10, border=4)
        try:
            self.current_frame = gen.generate(text, version=version, error_correction=ec)
            self.qr_display.set_frame(self.current_frame)
            self.btn_export.setEnabled(True)
            self.btn_fullscreen.setEnabled(True)
        except Exception as e:
            # e.g. DataOverflowError
            self.btn_export.setEnabled(False)
            self.btn_fullscreen.setEnabled(False)
            
    def export_png(self) -> None:
        if self.current_frame is None:
            return
            
        path, _ = QFileDialog.getSaveFileName(self, "Export QR Code", "qr_studio.png", "PNG Images (*.png)")
        if path:
            cv2.imwrite(path, self.current_frame)
            
    def show_fullscreen(self) -> None:
        if self.current_frame is None:
            return
            
        player = FullscreenPlayer(frames=[self.current_frame], fps=1.0, parent=self)
        player.exec()
