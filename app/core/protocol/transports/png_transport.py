"""
PNG transport stub — Phase 2 placeholder.

Full implementation added in Phase 4 (PNG Export/Import).
"""

from app.core.protocol.transport_interface import Transport, TransportRegistry


@TransportRegistry.register
class PNGTransport(Transport):
    """
    PNG folder transport — exports QR codes as numbered PNG files (sender)
    or reads from a folder of PNG images (receiver).

    No camera required.

    Full implementation: Phase 4.
    """

    name: str = "png"

    def send_frame(self, data: bytes) -> None:
        raise NotImplementedError("PNGTransport.send_frame — implemented in Phase 4")

    def receive_frame(self) -> bytes | None:
        raise NotImplementedError("PNGTransport.receive_frame — implemented in Phase 4")

    def is_available(self) -> bool:
        return True   # Always available — no hardware required
