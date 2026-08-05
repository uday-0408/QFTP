"""Tests for Live Transfer session using LiveQRTransport."""

import queue
import threading
import time
from pathlib import Path

import pytest
import numpy as np

from app.core.protocol.transfer_session import TransferSession
from app.core.protocol.transports.live_transport import LiveQRTransport
from app.core.chunker import FileMetadata


def test_live_transfer_roundtrip(tmp_path: Path):
    """Test full transfer from Sender to Receiver using LiveQRTransport."""
    
    # 1. Create a dummy file
    source_file = tmp_path / "source.txt"
    source_data = b"Hello, Live Transfer QR Test!" * 10
    source_file.write_bytes(source_data)
    
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    
    # 2. Shared frame queue simulating the camera feed
    frame_queue = queue.Queue(maxsize=100)
    
    # 3. Create transports
    def on_frame_out(frame: np.ndarray):
        # Sender pushes frame to Receiver's "camera" queue
        frame_queue.put(frame)
        
    sender_transport = LiveQRTransport(on_frame_out=on_frame_out, frame_rate=100.0)
    receiver_transport = LiveQRTransport(frame_in_queue=frame_queue)
    
    # 4. Create protocols
    from app.core.protocol.live_protocol import LiveProtocol
    sender_protocol = LiveProtocol(transport=sender_transport, qr_version=10)
    receiver_protocol = LiveProtocol(transport=receiver_transport)
    
    def on_sender_error(err):
        print(f"Sender Error: {err}")
        
    sender_thread = threading.Thread(
        target=sender_protocol.start_send,
        kwargs={
            "file_path": source_file, 
            "chunk_size": 150,
            "on_error": on_sender_error
        }
    )
    sender_thread.start()
    
    # 6. Receiver runs in main thread
    # Mock the progress/metadata callback to automatically accept transfer
    output_file_result = [None]
    
    def on_metadata(meta: FileMetadata):
        return True  # Accepted
        
    def on_complete(path: str):
        output_file_result[0] = Path(path)
        
    start_time = time.time()
    def is_cancelled():
        return time.time() - start_time > 5.0
        
    try:
        receiver_protocol.start_receive(
            output_dir=output_dir,
            on_metadata=on_metadata,
            on_complete=on_complete,
            is_cancelled=is_cancelled
        )
    except Exception as e:
        pytest.fail(f"Receiver failed: {e}")
        
    sender_thread.join(timeout=2.0)
    
    # 7. Verify
    output_file = output_file_result[0]
    assert output_file is not None
    assert output_file.exists()
    assert output_file.read_bytes() == source_data
