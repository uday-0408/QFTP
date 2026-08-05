"""
Video transport stub — Phase 2 placeholder.

Full implementation added in Phase 8 (Video Generator) and Phase 9 (Video Reader).
"""

from pathlib import Path
from app.core.protocol.transport_interface import Transport, TransportRegistry


@TransportRegistry.register
class VideoTransport(Transport):
    """
    Video transport — writes QR frames to an MP4/AVI file (sender) or
    reads frames from an existing video file (receiver).

    Full implementation: Phase 8 / Phase 9.
    """

    name: str = "video"

    def send_frame(self, data: bytes) -> None:
        raise NotImplementedError("VideoTransport.send_frame — implemented in Phase 8")

    def receive_frame(self) -> bytes | None:
        raise NotImplementedError("VideoTransport.receive_frame — implemented in Phase 9")

    def is_available(self) -> bool:
        try:
            import cv2  # noqa: F401
            return True
        except ImportError:
            return False
