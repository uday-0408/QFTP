"""
Tests for QRGenerator (app/core/qr_generator.py).

Tests encode/decode round-trips and validate image output properties.
Uses QRReader internally to verify the generated QR codes are decodable.
"""

import uuid

import numpy as np
import pytest

from app.core.packet import DataPacket, MetadataPacket, TransferMode
from app.core.qr_generator import QRGenerationError, QRGenerator
from app.core.qr_reader import QRReader


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def gen():
    return QRGenerator(box_size=10, border=4)


@pytest.fixture
def reader():
    return QRReader(preprocess=False)


# ---------------------------------------------------------------------------
# Basic generation tests
# ---------------------------------------------------------------------------

class TestQRGeneratorBasic:
    def test_generate_returns_numpy_array(self, gen):
        data = b"hello qr transfer"
        img = gen.generate(data, version=5, error_correction="M")
        assert isinstance(img, np.ndarray)

    def test_output_is_bgr(self, gen):
        img = gen.generate(b"test", version=5, error_correction="M")
        assert img.ndim == 3
        assert img.shape[2] == 3

    def test_output_dtype_uint8(self, gen):
        img = gen.generate(b"test", version=5, error_correction="M")
        assert img.dtype == np.uint8

    def test_empty_data_raises(self, gen):
        with pytest.raises(QRGenerationError):
            gen.generate(b"", version=5, error_correction="M")

    def test_invalid_ec_raises(self, gen):
        with pytest.raises(QRGenerationError):
            gen.generate(b"data", version=5, error_correction="X")

    def test_auto_version(self, gen):
        """Generate without specifying version — segno picks minimum."""
        data = b"short"
        img = gen.generate(data, version=None, error_correction="M")
        assert img.ndim == 3

    def test_various_ec_levels(self, gen):
        data = b"error correction test"
        for ec in ("L", "M", "Q", "H"):
            img = gen.generate(data, version=10, error_correction=ec)
            assert img.ndim == 3

    def test_target_size_resize(self, gen):
        img = gen.generate(b"resize test", version=5, error_correction="M", target_size=300)
        assert img.shape[0] == 300
        assert img.shape[1] == 300


# ---------------------------------------------------------------------------
# Round-trip tests (generate → decode)
# ---------------------------------------------------------------------------

class TestQRRoundTrip:
    """Verify that generated QR codes can be decoded back to original bytes."""

    def _round_trip(self, data: bytes, version: int = 10, ec: str = "M") -> bytes | None:
        gen = QRGenerator(box_size=10, border=4)
        reader = QRReader(preprocess=False)
        img = gen.generate(data, version=version, error_correction=ec)
        return reader.decode(img)

    def test_short_payload(self):
        data = b"hello"
        decoded = self._round_trip(data)
        assert decoded == data

    def test_binary_payload(self):
        data = bytes(range(100))
        decoded = self._round_trip(data, version=15, ec="M")
        assert decoded == data

    def test_uuid_bytes(self):
        data = uuid.uuid4().bytes  # 16 bytes
        decoded = self._round_trip(data, version=5, ec="M")
        assert decoded == data

    def test_data_packet_round_trip(self):
        tid = uuid.uuid4().bytes
        payload = b"chunk data " * 10
        packet = DataPacket(transfer_id=tid, packet_number=1, payload=payload)
        raw = packet.serialize()

        gen = QRGenerator(box_size=10, border=4)
        reader = QRReader(preprocess=False)
        img = gen.generate(raw, version=15, error_correction="M")
        decoded_raw = reader.decode(img)

        assert decoded_raw is not None
        recovered = DataPacket.deserialize(decoded_raw)
        assert recovered.transfer_id   == tid
        assert recovered.packet_number == 1
        assert recovered.payload       == payload

    def test_metadata_packet_round_trip(self):
        meta = MetadataPacket.create(
            mode=TransferMode.LIVE,
            total_packets=50,
            metadata_json='{"filename":"test.bin","size":1024}',
        )
        raw = meta.serialize()

        gen = QRGenerator(box_size=10, border=4)
        reader = QRReader(preprocess=False)
        img = gen.generate(raw, version=10, error_correction="M")
        decoded_raw = reader.decode(img)

        assert decoded_raw is not None
        recovered = MetadataPacket.deserialize(decoded_raw)
        assert recovered.total_packets == 50
        assert recovered.metadata_json == meta.metadata_json


class TestQRGeneratorEstimateVersion:
    def test_small_data_low_version(self, gen):
        version = gen.estimate_version(b"hi", "M")
        assert 1 <= version <= 5

    def test_large_data_higher_version(self, gen):
        small_ver = gen.estimate_version(b"x" * 10, "M")
        large_ver = gen.estimate_version(b"x" * 500, "M")
        assert large_ver > small_ver
