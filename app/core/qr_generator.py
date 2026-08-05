"""
QR code generator for QR Transfer.

Converts raw bytes (typically a serialised ``DataPacket`` or
``MetadataPacket``) into a QR code image represented as a NumPy array
(BGR, suitable for OpenCV / PySide6 display).

Primary library: ``segno``
  - Supports all QR versions (1–40) and all error-correction levels.
  - Auto-selects the minimum version when ``version=None``.
  - Outputs to in-memory PNG via ``BytesIO``.

Image pipeline
    bytes → base64.b64encode() → segno.make() → PNG (BytesIO) → PIL.Image → NumPy array (BGR)

The Base64 encoding step ensures compatibility with OpenCV's ``QRCodeDetector``,
which only reliably decodes alphanumeric/Latin-1 QR codes.  The ~33% size overhead
is accounted for in ``AdaptiveChunkCalculator`` chunk sizing.

Usage::

    gen = QRGenerator(box_size=10, border=4)
    frame = gen.generate(packet.serialize(), version=15, error_correction="M")
    # frame is a (H, W, 3) uint8 NumPy array in BGR colour space

    # QRReader will Base64-decode automatically when calling reader.decode()
"""

import base64
import io
from typing import Optional

import numpy as np
import segno


class QRGenerationError(Exception):
    """Raised when QR code generation fails."""


# Base64 padding marker embedded at the start so decoders can identify
# QR Transfer payloads without reading the full packet.
_B64_PREFIX: bytes = b""   # No prefix — Base64 string starts with a standard char


class QRGenerator:
    """
    Generate QR code images from raw bytes.

    Internally encodes all data as **Base64** before generating the QR code.
    This ensures compatibility with OpenCV's ``QRCodeDetector``, which cannot
    reliably decode QR codes containing raw binary byte-mode data.

    The corresponding ``QRReader`` automatically Base64-decodes the result.

    Each call to ``generate`` is stateless — safe to call from multiple
    threads simultaneously.

    Attributes:
        box_size:       Pixels per QR module.
        border:         Border width in modules (quiet zone).
        dark_colour:    Hex colour string for dark modules (default black).
        light_colour:   Hex colour string for light modules (default white).
    """

    def __init__(
        self,
        box_size:    int  = 10,
        border:      int  = 4,
        dark_colour: str  = "#000000",
        light_colour: str = "#FFFFFF",
    ) -> None:
        """
        Initialise the generator.

        Args:
            box_size:     Pixels per module.
            border:       Quiet zone width in modules.
            dark_colour:  Hex colour for dark (data) modules.
            light_colour: Hex colour for light (background) modules.
        """
        self.box_size     = box_size
        self.border       = border
        self.dark_colour  = dark_colour
        self.light_colour = light_colour

    # ------------------------------------------------------------------
    def generate(
        self,
        data:            bytes,
        version:         Optional[int] = None,
        error_correction: str          = "M",
        target_size:     Optional[int] = None,
    ) -> np.ndarray:
        """
        Generate a QR code image as a BGR NumPy array.

        Data is Base64-encoded before QR generation to ensure binary
        compatibility across all decoders (OpenCV, pyzbar, phone cameras).

        Args:
            data:             Raw bytes to encode.
            version:          QR version (1–40). ``None`` = auto-select minimum.
            error_correction: EC level ("L", "M", "Q", "H").
            target_size:      If set, resize the output image to
                              ``(target_size, target_size)`` pixels.

        Returns:
            ``(H, W, 3)`` uint8 NumPy array in **BGR** colour order.

        Raises:
            QRGenerationError: If data is empty, too large for the QR version,
                               or segno raises an error.
        """
        if not data:
            raise QRGenerationError("Cannot generate QR code from empty data.")

        ec_map = {"L": "L", "M": "M", "Q": "Q", "H": "H"}
        ec = ec_map.get(error_correction.upper())
        if ec is None:
            raise QRGenerationError(
                f"Invalid error-correction level: {error_correction!r}. "
                "Must be L, M, Q, or H."
            )

        # Encode as Base64 ASCII — fully compatible with all QR decoders
        b64_data: bytes = base64.b64encode(data)

        try:
            qr = segno.make(
                b64_data.decode("ascii"),   # Base64 is pure ASCII
                version=version,            # None → auto
                error=ec,
                boost_error=False,
            )
        except Exception as exc:
            raise QRGenerationError(f"segno failed to generate QR code: {exc}") from exc

        img_array = self._qr_to_numpy(qr)

        if target_size is not None:
            img_array = self._resize(img_array, target_size)

        return img_array

    # ------------------------------------------------------------------
    def generate_from_packet_bytes(
        self,
        packet_bytes:    bytes,
        version:         Optional[int] = None,
        error_correction: str          = "M",
        target_size:     Optional[int] = None,
    ) -> np.ndarray:
        """
        Convenience wrapper: generate a QR image from serialised packet bytes.

        Identical to ``generate()`` — provided for semantic clarity at call sites.
        """
        return self.generate(packet_bytes, version, error_correction, target_size)

    # ------------------------------------------------------------------
    def estimate_version(self, data: bytes, error_correction: str = "M") -> int:
        """
        Estimate the minimum QR version needed to hold *data* (as Base64).

        Since all data is Base64-encoded before QR generation, the version
        is estimated based on the Base64 representation of *data*.

        Args:
            data:             Raw bytes to measure.
            error_correction: EC level.

        Returns:
            Minimum QR version (1–40).

        Raises:
            QRGenerationError: If data exceeds maximum QR capacity.
        """
        ec = error_correction.upper()
        b64 = base64.b64encode(data).decode("ascii")
        try:
            qr = segno.make(b64, error=ec, boost_error=False)
            ver = qr.version
            # segno version can be "1"-"40" for standard QR or "M1"-"M4" for Micro QR.
            # We want only standard QR version integers.
            if isinstance(ver, str) and ver.isdigit():
                return int(ver)
            elif isinstance(ver, int):
                return ver
            # Micro QR or unknown — find smallest standard QR version that fits
            qr_std = segno.make(b64, error=ec, boost_error=False, micro=False)
            ver_std = qr_std.version
            return int(ver_std) if isinstance(ver_std, str) and ver_std.isdigit() else int(ver_std)
        except Exception as exc:
            raise QRGenerationError(f"Cannot estimate QR version: {exc}") from exc

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _qr_to_numpy(self, qr: segno.QRCode) -> np.ndarray:
        """Convert a segno QRCode object to a BGR NumPy array."""
        from PIL import Image

        buf = io.BytesIO()
        qr.save(
            buf,
            kind="png",
            scale=self.box_size,
            border=self.border,
            dark=self.dark_colour,
            light=self.light_colour,
        )
        buf.seek(0)

        pil_img = Image.open(buf).convert("RGB")
        arr = np.array(pil_img, dtype=np.uint8)
        # Convert RGB → BGR for OpenCV compatibility
        return arr[:, :, ::-1].copy()

    def _resize(self, img: np.ndarray, size: int) -> np.ndarray:
        """Resize *img* to (size, size) using nearest-neighbour interpolation."""
        import cv2
        return cv2.resize(img, (size, size), interpolation=cv2.INTER_NEAREST)
