"""
encoder.py

Responsibilities:
- Read file
- Split into chunks
- Create packets
- Encode packets as QR payloads

Does NOT:
- Read camera
- Handle ACKs
- Reassemble files
"""

class Encoder:
    def read_file(self, path):
        raise NotImplementedError

    def split_chunks(self, data, chunk_size):
        raise NotImplementedError

    def create_packet(self, chunk, index, total):
        raise NotImplementedError

    def encode_qr(self, packet):
        raise NotImplementedError
