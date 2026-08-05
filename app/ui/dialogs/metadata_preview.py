"""MetadataPreview dialog for confirming incoming transfers."""

from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFormLayout
from PySide6.QtCore import Qt

from app.core.chunker import FileMetadata
from app.ui.theme import Theme


class MetadataPreviewDialog(QDialog):
    """
    Dialog shown to the receiver when a metadata packet (Packet 0) is decoded.
    Asks the user to confirm or reject the incoming file.
    """

    def __init__(self, metadata: FileMetadata, parent=None) -> None:
        super().__init__(parent)
        self.metadata = metadata
        self.setWindowTitle("Incoming Transfer")
        self.setMinimumWidth(350)
        self.setStyleSheet(f"background-color: {Theme.BACKGROUND};")
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        title = QLabel("Incoming Transfer Request")
        title.setStyleSheet(f"color: {Theme.TEXT_PRIMARY}; font-size: 16px; font-weight: bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        # Form layout for metadata details
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        
        # Format size
        size_mb = self.metadata.original_filesize / (1024 * 1024)
        
        # Styling for labels
        lbl_style = f"color: {Theme.TEXT_SECONDARY};"
        val_style = f"color: {Theme.TEXT_PRIMARY}; font-weight: bold;"
        
        def add_row(label_text: str, value_text: str):
            lbl = QLabel(label_text)
            lbl.setStyleSheet(lbl_style)
            val = QLabel(value_text)
            val.setStyleSheet(val_style)
            form.addRow(lbl, val)

        add_row("Filename:", self.metadata.filename)
        add_row("Type:", "Folder (ZIP)" if self.metadata.is_folder else "File")
        add_row("Size:", f"{size_mb:.2f} MB")
        add_row("Packets:", str(self.metadata.total_packets))
        add_row("Compression:", self.metadata.compression_method.upper())

        layout.addLayout(form)

        # Buttons
        btn_layout = QHBoxLayout()
        
        self.btn_reject = QPushButton("Reject")
        self.btn_reject.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.SURFACE};
                color: {Theme.DANGER};
                border: 1px solid {Theme.DANGER};
                padding: 8px 16px;
                border-radius: 4px;
            }}
            QPushButton:hover {{ background-color: #ffe6e6; }}
        """)
        self.btn_reject.clicked.connect(self.reject)
        
        self.btn_accept = QPushButton("Accept")
        self.btn_accept.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY};
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }}
            QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
        """)
        self.btn_accept.clicked.connect(self.accept)

        btn_layout.addWidget(self.btn_reject)
        btn_layout.addWidget(self.btn_accept)

        layout.addLayout(btn_layout)
