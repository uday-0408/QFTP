"""Secure Protocol implementation."""

import time
import uuid
import queue
from pathlib import Path
from typing import Optional, Callable

from app.core.chunker import FileChunker, FileMetadata
from app.core.compressor import Compressor, CompressionMethod
from app.core.flags import PacketFlags
from app.core.packet import DataPacket, MetadataPacket, AckPacket, TransferMode, deserialize_any
from app.core.protocol.base_protocol import TransferProtocol, ProgressCallback, ErrorCallback, CompletionCallback
from app.core.protocol.transfer_session import TransferSession, SessionStatus
from app.core.protocol.transport_interface import Transport


class SecureProtocol(TransferProtocol):
    """
    Orchestrates secure file transfers over a bidirectional Transport.
    Uses Stop-and-Wait ARQ: sender waits for ACK before sending next packet.
    """

    def __init__(self, transport: Transport, qr_version: Optional[int] = None) -> None:
        super().__init__()
        self.transport = transport
        self.qr_version = qr_version
        self.compressor = Compressor()
        self._last_session = None

    def start_send(
        self,
        file_path: Path,
        chunk_size: int = 150,
        compression: CompressionMethod = CompressionMethod.NONE,
        on_progress: Optional[ProgressCallback] = None,
        on_error: Optional[ErrorCallback] = None,
        on_complete: Optional[CompletionCallback] = None,
        is_cancelled: Callable[[], bool] = lambda: False,
        is_folder: bool = False,
        original_folder_name: str = "",
    ) -> None:
        try:
            metadata = FileMetadata.from_file(file_path, chunk_size, is_folder=is_folder, original_folder_name=original_folder_name)
            metadata.transfer_mode = "secure"
            metadata.compression_method = compression.value
            
            import json
            transfer_id = uuid.UUID(metadata.sha256[:32]).bytes
            
            # Send metadata (Packet 0)
            meta_packet = MetadataPacket(
                transfer_id=transfer_id,
                mode=TransferMode.SECURE,
                total_packets=metadata.total_packets,
                metadata_json=json.dumps(metadata.to_dict()) if hasattr(metadata, 'to_dict') else json.dumps(metadata.__dict__)
            )
            
            # Stop-and-Wait for Metadata ACK
            self._send_and_wait_ack(meta_packet.serialize(), 0, is_cancelled)
            
            if on_progress:
                on_progress(0, metadata.total_packets + 1)
                
            # Send data chunks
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
                
                # Stop-and-Wait for Data ACK
                self._send_and_wait_ack(data_packet.serialize(), packet_num, is_cancelled)
                
                if on_progress:
                    on_progress(packet_num, metadata.total_packets + 1)
                packet_num += 1
                
            if on_complete and not is_cancelled():
                if on_progress:
                    on_progress(metadata.total_packets + 1, metadata.total_packets + 1)
                on_complete(None)
                
        except Exception as e:
            if on_error:
                on_error(str(e))

    def _send_and_wait_ack(self, frame_data: bytes, expected_ack_num: int, is_cancelled: Callable[[], bool]):
        """Helper to send a frame and wait for its ACK, retransmitting periodically."""
        import time
        RETRANSMIT_DELAY = 1.0  # seconds
        last_send_time = 0
        
        while not is_cancelled():
            now = time.time()
            if now - last_send_time > RETRANSMIT_DELAY:
                self.transport.send_frame(frame_data)
                last_send_time = now
                
            ack_bytes = self.transport.receive_frame()
            if ack_bytes:
                try:
                    packet = deserialize_any(ack_bytes)
                    if isinstance(packet, AckPacket) and packet.ack_number == expected_ack_num:
                        break
                except Exception:
                    pass
            else:
                time.sleep(0.01)

    def start_receive(
        self,
        output_dir: Path,
        on_progress: Optional[ProgressCallback] = None,
        on_error: Optional[ErrorCallback] = None,
        on_complete: Optional[CompletionCallback] = None,
        on_metadata: Optional[Callable[[FileMetadata], bool]] = None,
        is_cancelled: Callable[[], bool] = lambda: False,
    ) -> None:
        try:
            session = None
            f_out = None
            
            while not is_cancelled():
                frame_bytes = self.transport.receive_frame()
                if frame_bytes is None:
                    time.sleep(0.01)
                    continue
                    
                try:
                    packet = deserialize_any(frame_bytes)
                except Exception:
                    continue  # Decode/CRC failed, skip frame
                    
                if isinstance(packet, MetadataPacket):
                    import json
                    meta_dict = json.loads(packet.metadata_json)
                    meta = FileMetadata(**meta_dict)
                    
                    if session is None:
                        # Ask user to accept
                        if on_metadata and not on_metadata(meta):
                            break
                            
                        # Init session
                        session = TransferSession.create(
                            transfer_id=meta.sha256[:32],
                            transfer_mode="secure",
                            metadata=meta,
                            total_packets=meta.total_packets,
                            output_file=output_dir / meta.filename
                        )
                        self._last_session = session
                        f_out = open(session.output_file, "wb")
                        
                        if on_progress:
                            on_progress(0, session.total_packets + 1)
                            
                    # Send ACK for Metadata (Packet 0)
                    ack = AckPacket(transfer_id=packet.transfer_id, ack_number=0)
                    self.transport.send_frame(ack.serialize())
                            
                elif isinstance(packet, DataPacket):
                    if session is None:
                        continue  # Must receive metadata first
                        
                    # Send ACK for DataPacket
                    ack = AckPacket(transfer_id=packet.transfer_id, ack_number=packet.packet_number)
                    self.transport.send_frame(ack.serialize())
                        
                    if packet.packet_number in session.received_packets:
                        continue  # Already have it, but we acked it above anyway
                        
                    # Decompress
                    payload = packet.payload
                    if PacketFlags.COMPRESSED in packet.flags:
                        method = CompressionMethod(session.metadata.compression_method)
                        payload = self.compressor.decompress(payload, method)
                        
                    # Write
                    offset = (packet.packet_number - 1) * session.metadata.chunk_size
                    f_out.seek(offset)
                    f_out.write(payload)
                    
                    session.mark_received(packet.packet_number)
                    
                    if on_progress:
                        on_progress(len(session.received_packets), session.total_packets + 1)
                        
                    if len(session.received_packets) == session.total_packets:
                        f_out.close()
                        if on_progress:
                            on_progress(session.total_packets + 1, session.total_packets + 1)
                        if on_complete:
                            on_complete(str(session.output_file))
                        return
                        
        except Exception as e:
            if f_out:
                f_out.close()
            if on_error:
                on_error(str(e))

    def pause(self) -> None: pass
    def resume(self) -> None: pass
    def cancel(self) -> None: pass
