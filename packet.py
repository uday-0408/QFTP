"""
Packet definitions.

Suggested fields:
- magic
- version
- mode
- transfer_id
- packet_number
- total_packets
- payload_length
- crc32
- payload
"""

from dataclasses import dataclass

@dataclass
class Packet:
    packet_number: int
    total_packets: int
    payload: bytes
