"""Worker for running simulator."""

from pathlib import Path
from PySide6.QtCore import QThread, Signal
from app.core.simulator import Simulator, SimulationEvent
from app.core.compressor import CompressionMethod


class SimulatorWorker(QThread):
    """Runs the simulator in the background."""
    
    event_emitted = Signal(object) # SimulationEvent
    finished_success = Signal()
    finished_error = Signal(str)
    
    def __init__(self, file_path: Path, chunk_size: int, compression: CompressionMethod):
        super().__init__()
        self.file_path = file_path
        self.chunk_size = chunk_size
        self.compression = compression
        self._is_cancelled = False
        self.simulator = Simulator()
        
    def run(self):
        try:
            self.simulator.run(
                file_path=self.file_path,
                chunk_size=self.chunk_size,
                compression=self.compression,
                on_event=lambda e: self.event_emitted.emit(e),
                is_cancelled=lambda: self._is_cancelled
            )
            if not self._is_cancelled:
                self.finished_success.emit()
        except Exception as e:
            self.finished_error.emit(str(e))
            
    def cancel(self):
        self._is_cancelled = True
