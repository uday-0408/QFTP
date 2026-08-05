"""Benchmarking suite for QR Transfer."""

import time
import os
from dataclasses import dataclass
from typing import List, Dict, Any, Callable, Optional

from app.core.qr_generator import QRGenerator
from app.core.qr_reader import QRReader


@dataclass
class BenchmarkResult:
    """Results from a single benchmark run."""
    payload_size: int
    qr_version: Optional[int]
    error_correction: str
    encode_time_ms: float
    decode_time_ms: float
    success: bool
    error_msg: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "payload_size": self.payload_size,
            "qr_version": self.qr_version if self.qr_version else "Auto",
            "error_correction": self.error_correction,
            "encode_time_ms": round(self.encode_time_ms, 2),
            "decode_time_ms": round(self.decode_time_ms, 2),
            "success": self.success,
            "error_msg": self.error_msg
        }


class Benchmarker:
    """Measures end-to-end QR encoding and decoding performance."""
    
    def __init__(self):
        self.qr_gen = QRGenerator(box_size=10, border=4)
        self.qr_reader = QRReader()
        
    def run_suite(
        self,
        payload_sizes: List[int] = [50, 150, 300],
        versions: List[Optional[int]] = [None, 15, 30],
        ec_levels: List[str] = ["L", "M", "Q", "H"],
        on_progress: Optional[Callable[[int, int, BenchmarkResult], None]] = None,
        is_cancelled: Callable[[], bool] = lambda: False
    ) -> List[BenchmarkResult]:
        """
        Run the full benchmark suite.
        
        Args:
            payload_sizes: List of sizes in bytes.
            versions: List of QR versions to force (None for auto).
            ec_levels: List of error correction levels.
            on_progress: Callback invoked after each run.
            is_cancelled: Callback to abort early.
            
        Returns:
            List of BenchmarkResult objects.
        """
        results = []
        total_runs = len(payload_sizes) * len(versions) * len(ec_levels)
        current_run = 0
        
        for size in payload_sizes:
            data = os.urandom(size)
            for version in versions:
                for ec in ec_levels:
                    if is_cancelled():
                        return results
                        
                    result = self._run_single(data, size, version, ec)
                    results.append(result)
                    
                    current_run += 1
                    if on_progress:
                        on_progress(current_run, total_runs, result)
                        
        return results

    def _run_single(self, data: bytes, size: int, version: Optional[int], ec: str) -> BenchmarkResult:
        try:
            # Measure Encode
            t0 = time.perf_counter()
            frame = self.qr_gen.generate(data, version=version, error_correction=ec)
            t1 = time.perf_counter()
            
            # Measure Decode
            t2 = time.perf_counter()
            decoded = self.qr_reader.decode(frame)
            t3 = time.perf_counter()
            
            success = (decoded == data)
            error_msg = "" if success else "Decoded data mismatch"
            
            return BenchmarkResult(
                payload_size=size,
                qr_version=version,
                error_correction=ec,
                encode_time_ms=(t1 - t0) * 1000,
                decode_time_ms=(t3 - t2) * 1000,
                success=success,
                error_msg=error_msg
            )
            
        except Exception as e:
            return BenchmarkResult(
                payload_size=size,
                qr_version=version,
                error_correction=ec,
                encode_time_ms=0.0,
                decode_time_ms=0.0,
                success=False,
                error_msg=str(e)
            )
