"""Video generator for transferring files via exported video files."""

import cv2
import json
import uuid
from pathlib import Path
from typing import Callable, Optional

from app.core.chunker import FileChunker, FileMetadata
from app.core.compressor import Compressor, CompressionMethod
from app.core.flags import PacketFlags
from app.core.packet import DataPacket, MetadataPacket, TransferMode
from app.core.qr_generator import QRGenerator


class VideoGenerator:
    """Generates MP4 or AVI video files containing QR codes from a source file."""
    
    def __init__(self, fps: float = 10.0, qr_version: Optional[int] = None):
        self.fps = fps
        self.qr_version = qr_version
        self.qr_gen = QRGenerator(box_size=10, border=4)
        self.compressor = Compressor()
        
    def generate(
        self,
        file_path: Path,
        output_video: Path,
        chunk_size: int = 150,
        compression: CompressionMethod = CompressionMethod.NONE,
        is_folder: bool = False,
        original_folder_name: str = "",
        on_progress: Optional[Callable[[int, int], None]] = None,
        is_cancelled: Callable[[], bool] = lambda: False,
    ) -> Path:
        """
        Generate a video file encoding the given file/folder.
        
        Args:
            file_path: Source file or zip archive.
            output_video: Path to save the generated video.
            chunk_size: Bytes per QR code payload.
            compression: Compression method.
            is_folder: Whether the source was originally a folder.
            original_folder_name: Original folder name (if is_folder).
            on_progress: Callback taking (current_frame, total_frames).
            is_cancelled: Callback returning True to abort.
            
        Returns:
            Path to the generated video.
        """
        metadata = FileMetadata.from_file(
            file_path, chunk_size, is_folder=is_folder, original_folder_name=original_folder_name
        )
        metadata.transfer_mode = "video"
        metadata.compression_method = compression.value
        
        transfer_id = uuid.UUID(metadata.sha256[:32]).bytes
        total_packets = metadata.total_packets
        
        # 1. Create Metadata Packet
        meta_packet = MetadataPacket(
            transfer_id=transfer_id,
            mode=TransferMode.VIDEO,
            total_packets=total_packets,
            metadata_json=json.dumps(metadata.to_dict()) if hasattr(metadata, 'to_dict') else json.dumps(metadata.__dict__)
        )
        meta_frame = self.qr_gen.generate(meta_packet.serialize(), version=self.qr_version)
        height, width = meta_frame.shape[:2]
        
        # 2. Open VideoWriter
        fourcc = cv2.VideoWriter_fourcc(*'mp4v') if output_video.suffix.lower() == '.mp4' else cv2.VideoWriter_fourcc(*'XVID')
        
        writer = cv2.VideoWriter(str(output_video), fourcc, self.fps, (width, height))
        if not writer.isOpened():
            raise RuntimeError(f"Could not open VideoWriter for {output_video}")
            
        try:
            # Write metadata frame multiple times to ensure it's read
            for _ in range(int(self.fps)):
                if is_cancelled():
                    break
                writer.write(meta_frame)
                
            if on_progress:
                on_progress(0, total_packets + 1)
                
            chunker = FileChunker(file_path, chunk_size)
            packet_num = 1
            
            for chunk_idx, chunk in chunker.chunks():
                if is_cancelled():
                    break
                    
                flags = PacketFlags.NONE
                payload = chunk
                
                if compression != CompressionMethod.NONE:
                    payload = self.compressor.compress(chunk, compression)
                    flags |= PacketFlags.COMPRESSED
                    
                data_packet = DataPacket(
                    transfer_id=transfer_id,
                    packet_number=packet_num,
                    flags=flags,
                    payload=payload
                )
                
                frame = self.qr_gen.generate(data_packet.serialize(), version=self.qr_version)
                if frame.shape[:2] != (height, width):
                    # Resize if version changed (e.g. adaptive chunking)
                    frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_NEAREST)
                    
                writer.write(frame)
                
                if on_progress:
                    on_progress(packet_num, total_packets + 1)
                    
                packet_num += 1
                
            if on_progress:
                on_progress(total_packets + 1, total_packets + 1)
                
        finally:
            writer.release()
            
        if is_cancelled():
            output_video.unlink(missing_ok=True)
            raise InterruptedError("Video generation cancelled.")
            
        return output_video
