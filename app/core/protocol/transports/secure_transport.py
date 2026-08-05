"""Secure QR transport."""

from app.core.protocol.transport_interface import TransportRegistry
from app.core.protocol.transports.live_transport import LiveQRTransport

@TransportRegistry.register
class SecureQRTransport(LiveQRTransport):
    """
    Secure (Stop-and-Wait) QR transport.

    Inherits from LiveQRTransport because the low-level camera and screen 
    integration is identical. The protocol layer (SecureProtocol) manages 
    the bidirectional ACK logic using this transport.
    """
    name: str = "secure_qr"
