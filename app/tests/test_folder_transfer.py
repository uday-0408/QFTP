"""Test folder transfer functionality."""

import tempfile
import threading
import time
from pathlib import Path
import numpy as np
import pytest

from app.core.chunker import FileMetadata
from app.core.protocol.live_protocol import LiveProtocol
from app.core.protocol.transports.live_transport import LiveQRTransport
from app.core.folder_packer import FolderPacker


def test_folder_transfer_roundtrip():
    # 1. Setup temp dirs
    with tempfile.TemporaryDirectory() as sender_dir, tempfile.TemporaryDirectory() as receiver_dir:
        sender_path = Path(sender_dir) / "test_folder"
        sender_path.mkdir()
        (sender_path / "file1.txt").write_text("Hello Folder 1")
        (sender_path / "file2.txt").write_text("Hello Folder 2")
        (sender_path / "sub").mkdir()
        (sender_path / "sub" / "file3.txt").write_text("Hello Folder 3")
        
        output_dir = Path(receiver_dir)
        
        # 2. Setup Queues and Transports
        import queue
        frame_queue = queue.Queue()
        
        def on_frame_out(frame: np.ndarray):
            frame_queue.put(frame)
            
        sender_transport = LiveQRTransport(on_frame_out=on_frame_out, frame_rate=100.0)
        receiver_transport = LiveQRTransport(frame_in_queue=frame_queue)
        
        # 3. Setup Protocols
        sender_protocol = LiveProtocol(transport=sender_transport, qr_version=10)
        receiver_protocol = LiveProtocol(transport=receiver_transport)
        
        # 4. Pack folder
        packer = FolderPacker()
        zip_path = Path(sender_dir) / "test_folder.zip"
        packer.pack(sender_path, zip_path)
        
        # 5. Start sender thread
        sender_thread = threading.Thread(
            target=sender_protocol.start_send,
            kwargs={
                "file_path": zip_path,
                "chunk_size": 150,
                "is_folder": True,
                "original_folder_name": sender_path.name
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
                is_cancelled=is_cancelled
            )
        except Exception as e:
            pytest.fail(f"Receiver failed: {e}")
            
        sender_thread.join(timeout=2.0)
        
        # 7. Unpack manually (like receiver worker would)
        zip_output = output_file_result[0]
        assert zip_output is not None
        assert zip_output.exists()
        
        target_dir = output_dir / sender_path.name
        packer.unpack(zip_output, output_dir)
        
        # 8. Verify
        assert (target_dir / "file1.txt").read_text() == "Hello Folder 1"
        assert (target_dir / "file2.txt").read_text() == "Hello Folder 2"
        assert (target_dir / "sub" / "file3.txt").read_text() == "Hello Folder 3"
