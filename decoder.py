"""
decoder.py

Responsibilities:
- Decode QR payload
- Validate packet
- Return parsed packet
"""

class Decoder:
    def decode_qr(self, image):
        raise NotImplementedError

    def parse_packet(self, payload):
        raise NotImplementedError

    def verify_crc(self, packet):
        raise NotImplementedError
