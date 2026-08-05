"""Video reader for extracting files from transferred video files."""

import cv2
import json
from pathlib import Path
from typing import Callable, Optional

from app.core.chunker import FileMetadata
from app.core.compressor import Compressor, CompressionMethod
from app.core.flags import PacketFlags
from app.core.packet import DataPacket, MetadataPacket, deserialize_any
from app.core.protocol.transfer_session import TransferSession
from app.core.qr_reader import QRReader


class VideoReader:
    """Reads MP4 or AVI video files and decodes the embedded file."""
    
    def __init__(self):
        self.qr_reader = QRReader()
        self.compressor = Compressor()
        
    def read(
        self,
        video_path: Path,
        output_dir: Path,
        on_metadata: Optional[Callable[[FileMetadata], bool]] = None,
        on_progress: Optional[Callable[[int, int], None]] = None,
        is_cancelled: Callable[[], bool] = lambda: False,
    ) -> Path:
        """
        Extract the file encoded in a video.
        
        Args:
            video_path: Path to the video file.
            output_dir: Directory to save the extracted file.
            on_metadata: Callback taking FileMetadata. If it returns False, abort.
            on_progress: Callback taking (current_packet, total_packets).
            is_cancelled: Callback returning True to abort.
            
        Returns:
            Path to the extracted file or folder (if zip).
        """
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise RuntimeError(f"Could not open video file: {video_path}")
            
        session = None
        f_out = None
        
        try:
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            frame_idx = 0
            
            while not is_cancelled():
                ret, frame = cap.read()
                if not ret:
                    break
                    
                frame_idx += 1
                
                # Decode QR
                qr_bytes = self.qr_reader.decode(frame)
                if not qr_bytes:
                    continue
                    
                try:
                    packet = deserialize_any(qr_bytes)
                except Exception:
                    continue
                    
                if isinstance(packet, MetadataPacket):
                    if session is not None:
                        continue  # Already initialized
                        
                    meta_dict = json.loads(packet.metadata_json)
                    meta = FileMetadata(**meta_dict)
                    
                    if on_metadata and not on_metadata(meta):
                        raise InterruptedError("Transfer rejected by user.")
                        
                    session = TransferSession.create(
                        transfer_id=meta.sha256[:32],
                        transfer_mode="video",
                        metadata=meta,
                        total_packets=meta.total_packets,
                        output_file=output_dir / meta.filename
                    )
                    f_out = open(session.output_file, "wb")
                    
                    if on_progress:
                        on_progress(0, session.total_packets + 1)
                        
                elif isinstance(packet, DataPacket):
                    if session is None:
                        continue  # Cannot process data without metadata
                        
                    if packet.packet_number in session.received_packets:
                        continue
                        
                    payload = packet.payload
                    if PacketFlags.COMPRESSED in packet.flags:
                        method = CompressionMethod(session.metadata.compression_method)
                        payload = self.compressor.decompress(payload, method)
                        
                    offset = (packet.packet_number - 1) * session.metadata.chunk_size
                    f_out.seek(offset)
                    f_out.write(payload)
                    
                    session.mark_received(packet.packet_number)
                    
                    if on_progress:
                        on_progress(len(session.received_packets), session.total_packets + 1)
                        
                    if len(session.received_packets) == session.total_packets:
                        break
                        
            if session is None:
                raise RuntimeError("Failed to find valid metadata in video.")
                
            if not session.is_complete:
                missing = session.total_packets - len(session.received_packets)
                raise RuntimeError(f"Video ended abruptly. Missing {missing} packets.")
                
            if on_progress:
                on_progress(session.total_packets + 1, session.total_packets + 1)
                
            # If folder, unpack it
            meta = session.metadata
            output_path = session.output_file
            
            if meta.is_folder:
                from app.core.folder_packer import FolderPacker
                packer = FolderPacker()
                target_dir = output_dir
                packer.unpack(output_path, target_dir)
                output_path.unlink(missing_ok=True)
                output_path = target_dir / meta.original_folder_name
                
            return Path(output_path)
            
        finally:
            cap.release()
            if f_out:
                f_out.close()
