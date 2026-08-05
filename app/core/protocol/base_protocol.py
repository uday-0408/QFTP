"""
Abstract transfer protocol interface for QR Transfer.

``TransferProtocol`` is the contract between the UI layer (via QThread workers)
and the transport layer.  Every mode (Live, Secure, Video, PNG) implements
this interface, ensuring the UI controls (start, pause, resume, cancel) work
identically regardless of the active transport.

Concrete implementations live in ``app/core/protocol/transports/``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable, Optional

from app.core.chunker import FileMetadata
from app.core.protocol.transfer_session import TransferSession


# ---------------------------------------------------------------------------
# Callback types (type aliases for documentation clarity)
# ---------------------------------------------------------------------------
ProgressCallback = Callable[[int, int], None]   # (current, total)
ErrorCallback    = Callable[[str], None]         # (error_message)
CompletionCallback = Callable[[Optional[str]], None]  # (output_path_or_None)


class TransferProtocol(ABC):
    """
    Abstract base class for all transfer protocol implementations.

    A protocol orchestrates the full lifecycle of a transfer:
      - Building packets from file chunks
      - Coordinating with the transport (send / receive frames)
      - Handling ACKs, retries, and timeouts (Secure mode)
      - Tracking and persisting session state
      - Reconstructing the file on the receiver side

    Subclasses must implement ``start_send``, ``start_receive``,
    ``pause``, ``resume``, and ``cancel``.

    All callbacks are invoked from the same thread as the protocol — use
    Qt's signal/slot mechanism in the worker to relay them to the UI thread.
    """

    def __init__(self) -> None:
        """Initialise shared protocol state."""
        self._paused:    bool = False
        self._cancelled: bool = False

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @abstractmethod
    def start_send(
        self,
        session: TransferSession,
        on_progress: Optional[ProgressCallback] = None,
        on_error:    Optional[ErrorCallback]    = None,
        on_complete: Optional[CompletionCallback] = None,
    ) -> None:
        """
        Begin sending the file described by *session*.

        Implementations should:
          1. Open the source file via ``FileChunker``.
          2. Compress chunks (via ``Compressor``).
          3. Build ``DataPacket`` objects.
          4. Pass serialised packets to the transport's ``send_frame``.
          5. Update ``session`` and call callbacks after each packet.

        Args:
            session:     Active ``TransferSession`` with metadata and state.
            on_progress: Called with ``(packets_sent, total_packets)``.
            on_error:    Called with an error message string on failure.
            on_complete: Called with output path (or ``None``) on completion.
        """

    @abstractmethod
    def start_receive(
        self,
        session: TransferSession,
        on_progress: Optional[ProgressCallback] = None,
        on_error:    Optional[ErrorCallback]    = None,
        on_complete: Optional[CompletionCallback] = None,
    ) -> None:
        """
        Begin receiving packets for the transfer described by *session*.

        Implementations should:
          1. Read frames from the transport's ``receive_frame``.
          2. Deserialise and validate each packet (CRC check).
          3. Decompress the payload.
          4. Write chunk to the output file.
          5. Update ``session`` and call callbacks.
          6. Verify SHA-256 of the reconstructed file on completion.

        Args:
            session:     Active ``TransferSession``.
            on_progress: Called with ``(packets_received, total_packets)``.
            on_error:    Called with an error message string on failure.
            on_complete: Called with the output file path string on success.
        """

    @abstractmethod
    def pause(self) -> None:
        """Pause the current transfer. The transfer can be resumed later."""

    @abstractmethod
    def resume(self) -> None:
        """Resume a previously paused transfer."""

    @abstractmethod
    def cancel(self) -> None:
        """Cancel the current transfer immediately."""

    # ------------------------------------------------------------------
    # Shared helpers (available to all subclasses)
    # ------------------------------------------------------------------

    @property
    def is_paused(self) -> bool:
        """``True`` if the transfer is currently paused."""
        return self._paused

    @property
    def is_cancelled(self) -> bool:
        """``True`` if the transfer has been cancelled."""
        return self._cancelled

    def _set_paused(self, paused: bool) -> None:
        """Set the paused flag (call from subclass ``pause``/``resume``)."""
        self._paused = paused

    def _set_cancelled(self) -> None:
        """Set the cancelled flag (call from subclass ``cancel``)."""
        self._cancelled = True
