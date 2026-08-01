"""Video transfer page for QR Transfer application."""

from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QFileDialog, QTabWidget, QDialog
)
from PySide6.QtCore import Qt

from app.ui.pages.base_page import BasePage
from app.ui.theme import Theme
from app.ui.widgets.progress_card import ProgressCard
from app.workers.video_gen_worker import VideoGenWorker
from app.workers.video_read_worker import VideoReadWorker
from app.ui.dialogs.metadata_preview import MetadataPreviewDialog


class VideoPage(BasePage):
    """Video page - generate and read video files."""
    
    def __init__(self):
        """Initialize the video page."""
        super().__init__(title="Video Transfer", description="Encode files into MP4 videos or extract files from videos")
        
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{ border: 1px solid {Theme.BORDER}; border-radius: 4px; }}
            QTabBar::tab {{ background: {Theme.SURFACE}; color: {Theme.TEXT_SECONDARY}; padding: 8px 16px; border-radius: 4px; margin: 2px; }}
            QTabBar::tab:selected {{ background: {Theme.PRIMARY}; color: white; }}
        """)
        
        self.init_generator_tab()
        self.init_reader_tab()
        
        self.add_widget(self.tabs)
        
    def init_generator_tab(self) -> None:
        """Initialize the video generator tab."""
        self.gen_widget = QWidget()
        layout = QVBoxLayout(self.gen_widget)
        
        # Controls
        controls = QHBoxLayout()
        
        self.btn_select_gen = QPushButton("Select File")
        self.btn_select_gen.clicked.connect(self.select_gen_file)
        self.btn_select_folder = QPushButton("Select Folder")
        self.btn_select_folder.clicked.connect(self.select_gen_folder)
        
        for btn in [self.btn_select_gen, self.btn_select_folder]:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {Theme.SURFACE}; color: {Theme.TEXT_PRIMARY};
                    border: 1px solid {Theme.BORDER}; padding: 8px 16px; border-radius: 4px;
                }}
                QPushButton:hover {{ background-color: {Theme.SURFACE_HOVER}; }}
            """)
            controls.addWidget(btn)
            
        self.lbl_gen_selected = QLabel("No source selected")
        self.lbl_gen_selected.setStyleSheet(f"color: {Theme.TEXT_SECONDARY};")
        controls.addWidget(self.lbl_gen_selected)
        controls.addStretch()
        
        self.btn_start_gen = QPushButton("Generate Video")
        self.btn_start_gen.setEnabled(False)
        self.btn_start_gen.clicked.connect(self.start_generation)
        self.btn_start_gen.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.PRIMARY}; color: white; border: none; padding: 8px 24px; border-radius: 4px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {Theme.PRIMARY_HOVER}; }}
            QPushButton:disabled {{ background-color: {Theme.SURFACE}; color: {Theme.TEXT_DISABLED}; }}
        """)
        controls.addWidget(self.btn_start_gen)
        layout.addLayout(controls)
        
        # Progress
        self.gen_progress = ProgressCard(title="Generation Progress")
        layout.addWidget(self.gen_progress)
        layout.addStretch()
        
        self.tabs.addTab(self.gen_widget, "Generator")
        
        self.gen_source = None
        self.gen_is_folder = False
        self.gen_worker = None
        
    def init_reader_tab(self) -> None:
        """Initialize the video reader tab."""
        self.read_widget = QWidget()
        layout = QVBoxLayout(self.read_widget)
        
        # Input selection
        in_controls = QHBoxLayout()
        self.btn_select_video = QPushButton("Select Video")
        self.btn_select_video.clicked.connect(self.select_video_file)
        self.btn_select_video.setStyleSheet(self.btn_select_gen.styleSheet())
        in_controls.addWidget(self.btn_select_video)
        
        self.lbl_video_selected = QLabel("No video selected")
        self.lbl_video_selected.setStyleSheet(f"color: {Theme.TEXT_SECONDARY};")
        in_controls.addWidget(self.lbl_video_selected)
        in_controls.addStretch()
        layout.addLayout(in_controls)
        
        # Output selection
        out_controls = QHBoxLayout()
        self.btn_select_outdir = QPushButton("Select Output Folder")
        self.btn_select_outdir.clicked.connect(self.select_output_dir)
        self.btn_select_outdir.setStyleSheet(self.btn_select_gen.styleSheet())
        out_controls.addWidget(self.btn_select_outdir)
        
        self.lbl_outdir_selected = QLabel("No output folder selected")
        self.lbl_outdir_selected.setStyleSheet(f"color: {Theme.TEXT_SECONDARY};")
        out_controls.addWidget(self.lbl_outdir_selected)
        out_controls.addStretch()
        
        self.btn_start_read = QPushButton("Extract File")
        self.btn_start_read.setEnabled(False)
        self.btn_start_read.clicked.connect(self.start_reading)
        self.btn_start_read.setStyleSheet(self.btn_start_gen.styleSheet())
        out_controls.addWidget(self.btn_start_read)
        layout.addLayout(out_controls)
        
        # Progress
        self.read_progress = ProgressCard(title="Extraction Progress")
        layout.addWidget(self.read_progress)
        layout.addStretch()
        
        self.tabs.addTab(self.read_widget, "Reader")
        
        self.read_source = None
        self.read_outdir = None
        self.read_worker = None

    # Generator Methods
    def select_gen_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select File to Encode")
        if path:
            self.gen_source = Path(path)
            self.gen_is_folder = False
            self.lbl_gen_selected.setText(self.gen_source.name)
            self.btn_start_gen.setEnabled(True)
            
    def select_gen_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select Folder to Encode")
        if path:
            self.gen_source = Path(path)
            self.gen_is_folder = True
            self.lbl_gen_selected.setText(f"[Folder] {self.gen_source.name}")
            self.btn_start_gen.setEnabled(True)
            
    def start_generation(self) -> None:
        out_path, _ = QFileDialog.getSaveFileName(self, "Save Video As", f"{self.gen_source.name}.mp4", "Video Files (*.mp4 *.avi)")
        if not out_path:
            return
            
        self.btn_start_gen.setEnabled(False)
        self.gen_worker = VideoGenWorker(
            file_path=self.gen_source,
            output_video=Path(out_path),
            is_folder=self.gen_is_folder
        )
        self.gen_worker.progress.connect(self.gen_progress.update_progress)
        self.gen_worker.finished_success.connect(self.on_gen_success)
        self.gen_worker.finished_error.connect(self.on_gen_error)
        self.gen_worker.start()
        
    def on_gen_success(self, path: Path) -> None:
        self.lbl_gen_selected.setText(f"Success! Saved to {path.name}")
        self.lbl_gen_selected.setStyleSheet(f"color: {Theme.SUCCESS};")
        self.btn_start_gen.setEnabled(True)
        
    def on_gen_error(self, err: str) -> None:
        self.lbl_gen_selected.setText(f"Error: {err}")
        self.lbl_gen_selected.setStyleSheet(f"color: {Theme.DANGER};")
        self.btn_start_gen.setEnabled(True)

    # Reader Methods
    def select_video_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select Video File", "", "Video Files (*.mp4 *.avi)")
        if path:
            self.read_source = Path(path)
            self.lbl_video_selected.setText(self.read_source.name)
            self.check_read_ready()
            
    def select_output_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if path:
            self.read_outdir = Path(path)
            self.lbl_outdir_selected.setText(str(self.read_outdir))
            self.check_read_ready()
            
    def check_read_ready(self) -> None:
        self.btn_start_read.setEnabled(self.read_source is not None and self.read_outdir is not None)
        
    def start_reading(self) -> None:
        self.btn_start_read.setEnabled(False)
        self.read_worker = VideoReadWorker(
            video_path=self.read_source,
            output_dir=self.read_outdir
        )
        self.read_worker.progress.connect(self.read_progress.update_progress)
        self.read_worker.metadata_received.connect(self.on_metadata_received)
        self.read_worker.finished_success.connect(self.on_read_success)
        self.read_worker.finished_error.connect(self.on_read_error)
        self.read_worker.start()
        
    def on_metadata_received(self, metadata) -> None:
        dialog = MetadataPreviewDialog(metadata, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.read_worker.approve_metadata()
        else:
            self.read_worker.reject_metadata()
            
    def on_read_success(self, path: Path) -> None:
        self.lbl_outdir_selected.setText(f"Success! Extracted to {path.name}")
        self.lbl_outdir_selected.setStyleSheet(f"color: {Theme.SUCCESS};")
        self.btn_start_read.setEnabled(True)
        
    def on_read_error(self, err: str) -> None:
        self.lbl_outdir_selected.setText(f"Error: {err}")
        self.lbl_outdir_selected.setStyleSheet(f"color: {Theme.DANGER};")
        self.btn_start_read.setEnabled(True)
