"""
Tests for QRReader (app/core/qr_reader.py).

Tests cover:
  - OpenCV decode on generated QR codes
  - pyzbar fallback availability check
  - preprocessing pipeline
  - 100 random payload round-trips
  - None returned on non-QR images
"""

import uuid

import numpy as np
import pytest

from app.core.qr_generator import QRGenerator
from app.core.qr_reader import QRReader


def _make_qr(data: bytes, version: int = 10, ec: str = "M") -> np.ndarray:
    return QRGenerator(box_size=10, border=4).generate(data, version=version, error_correction=ec)


class TestQRReaderOpenCV:
    def test_decode_simple_bytes(self):
        data = b"hello reader"
        img = _make_qr(data)
        reader = QRReader(preprocess=False)
        result = reader.decode(img)
        assert result == data

    def test_decode_returns_none_on_blank(self):
        reader = QRReader(preprocess=False)
        blank = np.ones((300, 300, 3), dtype=np.uint8) * 255
        result = reader.decode(blank)
        assert result is None

    def test_decode_returns_none_on_none_input(self):
        reader = QRReader(preprocess=False)
        assert reader.decode(None) is None

    def test_decode_binary_data(self):
        data = bytes(range(50))
        img = _make_qr(data, version=10, ec="M")
        reader = QRReader(preprocess=False)
        result = reader.decode(img)
        assert result == data

    def test_opencv_only_decode(self):
        data = b"opencv only"
        img = _make_qr(data)
        reader = QRReader(preprocess=False)
        result = reader.decode_opencv_only(img)
        assert result == data

    def test_preprocessing_enabled(self):
        data = b"preprocess test"
        img = _make_qr(data)
        reader = QRReader(preprocess=True)
        result = reader.decode(img)
        assert result == data


class TestQRReaderAvailability:
    def test_is_pyzbar_available_returns_bool(self):
        reader = QRReader()
        result = reader.is_pyzbar_available()
        assert isinstance(result, bool)


class TestQRRoundTrip100:
    """Encode 100 random payloads and verify they all decode correctly."""

    def test_100_random_payloads(self):
        gen = QRGenerator(box_size=10, border=4)
        reader = QRReader(preprocess=False)
        failed = []

        for i in range(100):
            # Variable-length payloads: 1-50 bytes
            import os
            length = (i % 50) + 1
            data = os.urandom(length)
            try:
                img = gen.generate(data, version=15, error_correction="M")
                decoded = reader.decode(img)
                if decoded != data:
                    failed.append(f"idx={i}, len={length}: got {decoded!r}")
            except Exception as e:
                failed.append(f"idx={i}, len={length}: exception {e}")

        assert not failed, f"Round-trip failures:\n" + "\n".join(failed)

    def test_uuid_bytes_payloads(self):
        """16-byte UUID payloads (common transfer IDs) all decode correctly."""
        gen = QRGenerator(box_size=10, border=4)
        reader = QRReader(preprocess=False)
        for _ in range(20):
            data = uuid.uuid4().bytes
            img = gen.generate(data, version=5, error_correction="M")
            decoded = reader.decode(img)
            assert decoded == data


class TestQRReaderPreprocessing:
    def test_preprocess_does_not_crash(self):
        reader = QRReader(preprocess=True)
        frame = np.zeros((200, 200, 3), dtype=np.uint8)
        # Should not raise — even on all-black image
        result = reader.decode(frame)
        assert result is None  # No QR in blank frame
