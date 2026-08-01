"""
ACK manager for Secure (Stop-and-Wait) transfer mode.

Responsibilities
    - Generate an ``AckPacket`` for a successfully received ``DataPacket``
    - Verify that an incoming ``AckPacket`` acknowledges the expected number
    - Track the ACK timeout window

Usage (receiver side)::

    ack_mgr = AckManager(transfer_id=session.transfer_id.encode())
    ack_packet = ack_mgr.generate_ack(received_data_packet)
    # → display ack_packet.serialize() as a QR code for the sender to scan

Usage (sender side)::

    ack_mgr = AckManager(transfer_id=session.transfer_id.encode())
    if ack_mgr.verify_ack(scanned_ack_packet, expected_packet_number=5):
        # ACK confirmed — send next packet
"""

import time
from typing import Optional

from app.core.packet import AckPacket, DataPacket


class AckTimeoutError(Exception):
    """Raised when an ACK is not received within the timeout window."""


class AckManager:
    """
    ACK generation and verification for Secure transfer mode.

    Thread-safe when used with one instance per transfer direction.

    Attributes:
        transfer_id: 16-byte UUID (must match the MetadataPacket).
        timeout:     Seconds to wait for an ACK before timing out.
    """

    def __init__(self, transfer_id: bytes, timeout: float = 5.0) -> None:
        """
        Initialise the manager.

        Args:
            transfer_id: 16-byte UUID from the MetadataPacket.
            timeout:     ACK timeout in seconds (default 5.0).
        """
        self.transfer_id: bytes = transfer_id
        self.timeout:     float = timeout
        self._sent_at:    Optional[float] = None

    # ------------------------------------------------------------------
    def generate_ack(self, data_packet: DataPacket) -> AckPacket:
        """
        Create an ``AckPacket`` for a received ``DataPacket``.

        Args:
            data_packet: The successfully received and validated DataPacket.

        Returns:
            An ``AckPacket`` ready to be serialised and displayed as a QR code.
        """
        return AckPacket(
            transfer_id=self.transfer_id,
            ack_number=data_packet.packet_number,
        )

    # ------------------------------------------------------------------
    def verify_ack(
        self,
        ack_packet: AckPacket,
        expected_packet_number: int,
    ) -> bool:
        """
        Verify that *ack_packet* acknowledges the expected packet number.

        Also validates that the transfer ID matches this session.

        Args:
            ack_packet:              The received ``AckPacket``.
            expected_packet_number:  The packet number we are waiting for.

        Returns:
            ``True`` if the ACK is valid and matches, ``False`` otherwise.
        """
        if ack_packet.transfer_id != self.transfer_id:
            return False
        return ack_packet.ack_number == expected_packet_number

    # ------------------------------------------------------------------
    def start_timer(self) -> None:
        """Record the moment a packet was sent (starts the timeout clock)."""
        self._sent_at = time.monotonic()

    # ------------------------------------------------------------------
    def is_timed_out(self) -> bool:
        """
        Check whether the ACK timeout has expired.

        Returns:
            ``True`` if more than ``self.timeout`` seconds have elapsed since
            ``start_timer()`` was called.  ``False`` if the timer has not
            been started.
        """
        if self._sent_at is None:
            return False
        return (time.monotonic() - self._sent_at) >= self.timeout

    # ------------------------------------------------------------------
    def elapsed(self) -> float:
        """
        Return elapsed time since the timer was started.

        Returns:
            Elapsed seconds, or 0.0 if the timer has not been started.
        """
        if self._sent_at is None:
            return 0.0
        return time.monotonic() - self._sent_at

    # ------------------------------------------------------------------
    def reset_timer(self) -> None:
        """Reset the timeout clock (call after a retry)."""
        self._sent_at = None
