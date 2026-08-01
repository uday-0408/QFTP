"""Simulator for QR Transfer."""

from pathlib import Path
from dataclasses import dataclass
from typing import Callable, Any, Optional

import numpy as np

from app.core.chunker import FileChunker, FileMetadata
from app.core.compressor import Compressor, CompressionMethod
from app.core.flags import PacketFlags
from app.core.packet import DataPacket, MetadataPacket, TransferMode, deserialize_any
from app.core.qr_generator import QRGenerator
from app.core.qr_reader import QRReader


@dataclass
class SimulationEvent:
    step: str           # "metadata", "chunk", "encode", "decode", "write", "error"
    message: str
    frame: Optional[np.ndarray] = None
    packet_number: int = 0
    total_packets: int = 0


class Simulator:
    """Simulates a file transfer to visualize the internals."""
    
    def __init__(self):
        self.qr_gen = QRGenerator(box_size=8, border=4)
        self.qr_reader = QRReader()
        self.compressor = Compressor()
        
    def run(
        self,
        file_path: Path,
        chunk_size: int = 150,
        compression: CompressionMethod = CompressionMethod.NONE,
        on_event: Optional[Callable[[SimulationEvent], None]] = None,
        is_cancelled: Callable[[], bool] = lambda: False
    ):
        """Run the simulation, emitting events at every step."""
        try:
            if on_event:
                on_event(SimulationEvent("metadata", "Analyzing file and creating metadata..."))
                
            metadata = FileMetadata.from_file(file_path, chunk_size)
            metadata.transfer_mode = "simulator"
            metadata.compression_method = compression.value
            
            import json
            import uuid
            transfer_id = uuid.UUID(metadata.sha256[:32]).bytes
            total_packets = metadata.total_packets
            
            # Metadata packet
            meta_packet = MetadataPacket(
                transfer_id=transfer_id,
                mode=TransferMode.LIVE,
                total_packets=total_packets,
                metadata_json=json.dumps(metadata.to_dict()) if hasattr(metadata, 'to_dict') else json.dumps(metadata.__dict__)
            )
            
            if on_event:
                frame = self.qr_gen.generate(meta_packet.serialize())
                on_event(SimulationEvent(
                    "encode", 
                    f"Generated Metadata QR Code ({len(meta_packet.serialize())} bytes)", 
                    frame, 0, total_packets
                ))
                
            chunker = FileChunker(file_path, chunk_size)
            packet_num = 1
            
            for chunk_idx, chunk in chunker.chunks():
                if is_cancelled():
                    break
                    
                flags = PacketFlags.NONE
                payload = chunk
                
                if compression != CompressionMethod.NONE:
                    if on_event:
                        on_event(SimulationEvent("chunk", f"Compressing chunk {packet_num}...", packet_number=packet_num, total_packets=total_packets))
                    payload = self.compressor.compress(chunk, compression)
                    flags |= PacketFlags.COMPRESSED
                    
                data_packet = DataPacket(
                    transfer_id=transfer_id,
                    packet_number=packet_num,
                    flags=flags,
                    payload=payload
                )
                
                # Encode
                raw_bytes = data_packet.serialize()
                frame = self.qr_gen.generate(raw_bytes)
                if on_event:
                    on_event(SimulationEvent(
                        "encode",
                        f"Encoded Packet {packet_num} -> QR ({len(raw_bytes)} bytes)",
                        frame, packet_num, total_packets
                    ))
                    
                # Decode
                decoded_bytes = self.qr_reader.decode(frame)
                if not decoded_bytes:
                    if on_event:
                        on_event(SimulationEvent("error", f"Failed to decode QR for packet {packet_num}"))
                    continue
                    
                parsed_packet = deserialize_any(decoded_bytes)
                
                if on_event:
                    on_event(SimulationEvent(
                        "decode",
                        f"Decoded Packet {parsed_packet.packet_number} successfully.",
                        frame, packet_num, total_packets
                    ))
                    
                packet_num += 1
                import time
                time.sleep(0.05)  # Slight delay to make visualization visible
                
        except Exception as e:
            if on_event:
                on_event(SimulationEvent("error", f"Simulation failed: {e}"))
