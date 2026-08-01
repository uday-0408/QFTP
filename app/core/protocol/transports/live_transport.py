"""
Live QR transport stub — Phase 2 placeholder.

Full implementation added in Phase 5 (Live Transfer).
Registered here so ``TransportRegistry.discover()`` finds it from Phase 2.
"""

from app.core.protocol.transport_interface import Transport, TransportRegistry


@TransportRegistry.register
class LiveQRTransport(Transport):
    """
    Live QR transport — displays QR codes on screen and reads from camera.

    Sender side: encodes each packet as a QR code displayed full-screen.
    Receiver side: decodes QR codes from a camera frame stream.

    Full implementation: Phase 5.
    """

    name: str = "live_qr"

    def __init__(self, on_frame_out=None, frame_in_queue=None, frame_rate=10.0) -> None:
        """
        Initialise Live QR transport.

        Args:
            on_frame_out: Callback ``(np.ndarray) -> None`` called when a QR
                          code needs to be displayed (Sender).
            frame_in_queue: ``queue.Queue`` containing camera frames to decode (Receiver).
            frame_rate: Sender frame rate (QR codes per second).
        """
        super().__init__()
        self.on_frame_out = on_frame_out
        self.frame_in_queue = frame_in_queue
        self.frame_rate = frame_rate
        self.qr_gen = None
        self.qr_reader = None

    def send_frame(self, data: bytes) -> None:
        """Encode data to QR and send to UI callback."""
        import time
        from app.core.qr_generator import QRGenerator

        if self.on_frame_out is None:
            raise RuntimeError("LiveQRTransport requires on_frame_out callback to send frames")

        if self.qr_gen is None:
            self.qr_gen = QRGenerator(box_size=10, border=4)

        # Generate QR code
        frame = self.qr_gen.generate(data)

        # Emit to UI
        self.on_frame_out(frame)
        
        # Enforce frame rate (very naive pacing, in reality protocol handles this better)
        time.sleep(1.0 / self.frame_rate)

    def receive_frame(self) -> bytes | None:
        """Pop a frame from the queue and decode it."""
        from app.core.qr_reader import QRReader
        import queue

        if self.frame_in_queue is None:
            raise RuntimeError("LiveQRTransport requires frame_in_queue to receive frames")

        if self.qr_reader is None:
            self.qr_reader = QRReader(preprocess=True)

        try:
            # Block briefly for a frame
            img = self.frame_in_queue.get(timeout=0.5)
            # Try to decode
            decoded = self.qr_reader.decode(img)
            if decoded:
                print("Decoded a QR!")
            else:
                print("Failed to decode frame!")
            return decoded
        except queue.Empty:
            print("Queue empty!")
            return None

    def is_available(self) -> bool:
        """Always available as it relies on UI/Queues provided at init."""
        return True
