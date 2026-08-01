"""Test secure transfer functionality."""

import tempfile
import threading
import time
from pathlib import Path
import numpy as np
import pytest

from app.core.chunker import FileMetadata
from app.core.protocol.secure_protocol import SecureProtocol
from app.core.protocol.transports.secure_transport import SecureQRTransport

def test_secure_transfer_roundtrip():
    import queue
    # 1. Setup temp files
    with tempfile.TemporaryDirectory() as sender_dir, tempfile.TemporaryDirectory() as receiver_dir:
        source_file = Path(sender_dir) / "source.txt"
        source_data = b"Hello, Secure Transfer QR Test! " * 10
        source_file.write_bytes(source_data)
        
        output_dir = Path(receiver_dir)
        
        # 2. Setup bidirectional Queues
        sender_to_receiver = queue.Queue()
        receiver_to_sender = queue.Queue()
        
        def sender_on_frame_out(frame: np.ndarray):
            sender_to_receiver.put(frame)
            
        def receiver_on_frame_out(frame: np.ndarray):
            receiver_to_sender.put(frame)
            
        # 3. Create transports
        sender_transport = SecureQRTransport(
            on_frame_out=sender_on_frame_out, 
            frame_in_queue=receiver_to_sender,
            frame_rate=100.0
        )
        receiver_transport = SecureQRTransport(
            on_frame_out=receiver_on_frame_out,
            frame_in_queue=sender_to_receiver,
            frame_rate=100.0
        )
        
        # 4. Create protocols
        sender_protocol = SecureProtocol(transport=sender_transport, qr_version=10)
        receiver_protocol = SecureProtocol(transport=receiver_transport)
        
        # 5. Run in threads to avoid blocking
        sender_thread = threading.Thread(
            target=sender_protocol.start_send,
            kwargs={
                "file_path": source_file, 
                "chunk_size": 150,
                "on_error": lambda e: print(f"Sender error: {e}")
            }
        )
        sender_thread.start()
        
        # 6. Receiver runs in main thread
        output_file_result = [None]
        
        def on_metadata(meta: FileMetadata):
            return True
            
        def on_complete(path: str):
            output_file_result[0] = Path(path)
            
        start_time = time.time()
        def is_cancelled():
            return time.time() - start_time > 10.0
            
        try:
            receiver_protocol.start_receive(
                output_dir=output_dir,
                on_metadata=on_metadata,
                on_complete=on_complete,
                is_cancelled=is_cancelled,
                on_error=lambda e: print(f"Receiver error: {e}")
            )
        except Exception as e:
            pytest.fail(f"Receiver failed: {e}")
            
        sender_thread.join(timeout=2.0)
        
        # 7. Verify
        output_file = output_file_result[0]
        assert output_file is not None
        assert output_file.exists()
        assert output_file.read_bytes() == source_data
