"""
Packet flags for the QR Transfer protocol.

Flags are embedded in every packet header as a single-byte bitmask.
They allow the receiver to immediately identify packet type and payload
properties without a full deserialization pass.
"""

from enum import IntFlag


class PacketFlags(IntFlag):
    """
    Bitmask flags embedded at byte-offset 4 in every packet header.

    Multiple flags may be combined with bitwise OR.
    A plain data packet carries ``NONE`` (0x00).

    Example::

        flags = PacketFlags.COMPRESSED | PacketFlags.METADATA
        if PacketFlags.METADATA in flags:
            ...
    """

    NONE       = 0x00  # Regular data packet — no special properties
    METADATA   = 0x01  # Packet 0: carries FileMetadata JSON payload
    ACK        = 0x02  # Acknowledgement packet (Secure mode only)
    END_OF_TX  = 0x04  # End-of-transfer sentinel
    RESUME     = 0x08  # Resume checkpoint marker (partial transfer)
    KEEP_ALIVE = 0x10  # Keep-alive heartbeat (no payload)
    COMPRESSED = 0x20  # Payload has been compressed (method in MetadataPacket)
    ENCRYPTED  = 0x40  # Payload is encrypted (future — not yet implemented)
    IS_FOLDER  = 0x80  # Transfer source is a folder (packed as ZIP)
