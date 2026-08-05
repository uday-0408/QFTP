"""Tests for Simulator."""

import tempfile
from pathlib import Path

from app.core.simulator import Simulator, SimulationEvent
from app.core.compressor import CompressionMethod


def test_simulator_run():
    with tempfile.TemporaryDirectory() as td:
        file_path = Path(td) / "test.txt"
        file_path.write_bytes(b"Simulator test! " * 20)
        
        sim = Simulator()
        events = []
        
        def on_event(event: SimulationEvent):
            events.append(event)
            
        sim.run(
            file_path=file_path,
            chunk_size=50,
            compression=CompressionMethod.NONE,
            on_event=on_event
        )
        
        assert len(events) > 0
        steps = [e.step for e in events]
        
        # Verify order
        assert steps[0] == "metadata"
        assert steps[1] == "encode" # Metadata QR
        # For each chunk, it encodes then decodes
        assert "encode" in steps
        assert "decode" in steps
        assert "error" not in steps
