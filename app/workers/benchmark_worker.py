"""Worker for running benchmarks."""

from PySide6.QtCore import QThread, Signal
from app.core.benchmarker import Benchmarker, BenchmarkResult


class BenchmarkWorker(QThread):
    """Runs the benchmark suite in the background."""
    
    progress = Signal(int, int, BenchmarkResult)
    finished_success = Signal(list)
    finished_error = Signal(str)
    
    def __init__(self, payload_sizes, versions, ec_levels):
        super().__init__()
        self.payload_sizes = payload_sizes
        self.versions = versions
        self.ec_levels = ec_levels
        self._is_cancelled = False
        self.benchmarker = Benchmarker()
        
    def run(self):
        try:
            results = self.benchmarker.run_suite(
                payload_sizes=self.payload_sizes,
                versions=self.versions,
                ec_levels=self.ec_levels,
                on_progress=lambda curr, tot, res: self.progress.emit(curr, tot, res),
                is_cancelled=lambda: self._is_cancelled
            )
            self.finished_success.emit(results)
        except Exception as e:
            self.finished_error.emit(str(e))
            
    def cancel(self):
        self._is_cancelled = True
