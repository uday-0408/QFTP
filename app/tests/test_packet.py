"""
Tests for the packet serialization system (app/core/packet.py).

Covers:
  - MetadataPacket serialize / deserialize round-trip
  - DataPacket serialize / deserialize round-trip
  - AckPacket serialize / deserialize round-trip
  - Magic number validation
  - CRC32 corruption detection
  - Packet type detection
  - deserialize_any dispatcher
  - Flag combinations
"""

import struct
import uuid

import pytest

from app.core.flags import PacketFlags
from app.core.packet import (
    MAGIC,
    PROTOCOL_VERSION,
    AckPacket,
    DataPacket,
    MetadataPacket,
    TransferMode,
    deserialize_any,
    detect_packet_type,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_transfer_id() -> bytes:
    return uuid.uuid4().bytes


def _make_metadata(transfer_id: bytes | None = None) -> MetadataPacket:
    return MetadataPacket(
        transfer_id=transfer_id or _make_transfer_id(),
        mode=TransferMode.LIVE,
        total_packets=100,
        metadata_json='{"filename":"test.png","size":1024}',
    )


def _make_data(transfer_id: bytes | None = None, number: int = 1) -> DataPacket:
    tid = transfer_id or _make_transfer_id()
    return DataPacket(
        transfer_id=tid,
        packet_number=number,
        payload=b"hello world payload data",
    )


def _make_ack(transfer_id: bytes | None = None, ack_number: int = 5) -> AckPacket:
    return AckPacket(
        transfer_id=transfer_id or _make_transfer_id(),
        ack_number=ack_number,
    )


# ---------------------------------------------------------------------------
# MetadataPacket tests
# ---------------------------------------------------------------------------

class TestMetadataPacket:
    def test_round_trip_basic(self):
        meta = _make_metadata()
        data = meta.serialize()
        recovered = MetadataPacket.deserialize(data)
        assert recovered.transfer_id   == meta.transfer_id
        assert recovered.mode          == meta.mode
        assert recovered.total_packets == meta.total_packets
        assert recovered.metadata_json == meta.metadata_json

    def test_header_size_constant(self):
        meta = _make_metadata()
        raw = meta.serialize()
        assert len(raw) >= MetadataPacket.HEADER_SIZE

    def test_magic_embedded(self):
        raw = _make_metadata().serialize()
        magic = struct.unpack_from(">I", raw)[0]
        assert magic == MAGIC

    def test_metadata_flag_set(self):
        raw = _make_metadata().serialize()
        flags = PacketFlags(raw[4])
        assert PacketFlags.METADATA in flags

    def test_create_factory(self):
        meta = MetadataPacket.create(
            mode=TransferMode.VIDEO,
            total_packets=42,
            metadata_json='{"x":1}',
        )
        assert meta.total_packets == 42
        assert len(meta.transfer_id) == 16

    def test_invalid_magic_raises(self):
        raw = bytearray(_make_metadata().serialize())
        raw[0] = 0xFF  # corrupt magic
        with pytest.raises(ValueError, match="magic"):
            MetadataPacket.deserialize(bytes(raw))

    def test_crc_corruption_raises(self):
        raw = bytearray(_make_metadata().serialize())
        # Flip a bit in the payload area (after header)
        if len(raw) > MetadataPacket.HEADER_SIZE:
            raw[-1] ^= 0xFF
        with pytest.raises(ValueError, match="CRC32"):
            MetadataPacket.deserialize(bytes(raw))

    def test_truncated_data_raises(self):
        with pytest.raises(ValueError):
            MetadataPacket.deserialize(b"\x51\x52\x54\x46")  # just 4 bytes

    def test_various_modes(self):
        for mode in (TransferMode.LIVE, TransferMode.SECURE, TransferMode.VIDEO):
            meta = MetadataPacket.create(mode, 1, "{}")
            raw = meta.serialize()
            recovered = MetadataPacket.deserialize(raw)
            assert recovered.mode == mode

    def test_large_json_payload(self):
        big_json = '{"key":"' + ("x" * 500) + '"}'
        meta = MetadataPacket.create(TransferMode.LIVE, 10, big_json)
        raw = meta.serialize()
        recovered = MetadataPacket.deserialize(raw)
        assert recovered.metadata_json == big_json


# ---------------------------------------------------------------------------
# DataPacket tests
# ---------------------------------------------------------------------------

class TestDataPacket:
    def test_round_trip_basic(self):
        pkt = _make_data()
        raw = pkt.serialize()
        recovered = DataPacket.deserialize(raw)
        assert recovered.transfer_id   == pkt.transfer_id
        assert recovered.packet_number == pkt.packet_number
        assert recovered.payload       == pkt.payload

    def test_header_size_constant(self):
        pkt = _make_data()
        raw = pkt.serialize()
        assert len(raw) >= DataPacket.HEADER_SIZE

    def test_magic_embedded(self):
        raw = _make_data().serialize()
        assert struct.unpack_from(">I", raw)[0] == MAGIC

    def test_flags_no_metadata_no_ack(self):
        raw = _make_data().serialize()
        flags = PacketFlags(raw[4])
        assert PacketFlags.METADATA not in flags
        assert PacketFlags.ACK not in flags

    def test_compressed_flag(self):
        pkt = DataPacket(
            transfer_id=_make_transfer_id(),
            packet_number=1,
            payload=b"compressed_data",
            flags=PacketFlags.COMPRESSED,
        )
        raw = pkt.serialize()
        recovered = DataPacket.deserialize(raw)
        assert PacketFlags.COMPRESSED in recovered.flags

    def test_invalid_magic_raises(self):
        raw = bytearray(_make_data().serialize())
        raw[2] ^= 0xFF
        with pytest.raises(ValueError, match="magic"):
            DataPacket.deserialize(bytes(raw))

    def test_crc_corruption_raises(self):
        raw = bytearray(_make_data().serialize())
        # Corrupt payload byte
        raw[-1] ^= 0x01
        with pytest.raises(ValueError, match="CRC32"):
            DataPacket.deserialize(bytes(raw))

    def test_empty_payload(self):
        pkt = DataPacket(_make_transfer_id(), 1, b"")
        raw = pkt.serialize()
        recovered = DataPacket.deserialize(raw)
        assert recovered.payload == b""

    def test_max_packet_number(self):
        pkt = DataPacket(_make_transfer_id(), 65535, b"x")
        raw = pkt.serialize()
        recovered = DataPacket.deserialize(raw)
        assert recovered.packet_number == 65535

    def test_binary_payload(self):
        payload = bytes(range(256))
        pkt = DataPacket(_make_transfer_id(), 1, payload)
        raw = pkt.serialize()
        recovered = DataPacket.deserialize(raw)
        assert recovered.payload == payload


# ---------------------------------------------------------------------------
# AckPacket tests
# ---------------------------------------------------------------------------

class TestAckPacket:
    def test_round_trip(self):
        ack = _make_ack(ack_number=42)
        raw = ack.serialize()
        recovered = AckPacket.deserialize(raw)
        assert recovered.transfer_id == ack.transfer_id
        assert recovered.ack_number  == ack.ack_number

    def test_fixed_size(self):
        raw = _make_ack().serialize()
        assert len(raw) == AckPacket.FIXED_SIZE

    def test_ack_flag_set(self):
        raw = _make_ack().serialize()
        flags = PacketFlags(raw[4])
        assert PacketFlags.ACK in flags

    def test_no_metadata_flag(self):
        raw = _make_ack().serialize()
        flags = PacketFlags(raw[4])
        assert PacketFlags.METADATA not in flags

    def test_crc_corruption_raises(self):
        raw = bytearray(_make_ack().serialize())
        raw[-2] ^= 0xFF
        with pytest.raises(ValueError, match="CRC32"):
            AckPacket.deserialize(bytes(raw))

    def test_various_ack_numbers(self):
        for n in (0, 1, 100, 65534, 65535):
            ack = AckPacket(_make_transfer_id(), n)
            recovered = AckPacket.deserialize(ack.serialize())
            assert recovered.ack_number == n


# ---------------------------------------------------------------------------
# Type detection and dispatcher
# ---------------------------------------------------------------------------

class TestTypeDetection:
    def test_detect_metadata(self):
        raw = _make_metadata().serialize()
        assert detect_packet_type(raw) == "metadata"

    def test_detect_data(self):
        raw = _make_data().serialize()
        assert detect_packet_type(raw) == "data"

    def test_detect_ack(self):
        raw = _make_ack().serialize()
        assert detect_packet_type(raw) == "ack"

    def test_too_short_raises(self):
        with pytest.raises(ValueError):
            detect_packet_type(b"\x51\x52")

    def test_invalid_magic_raises(self):
        with pytest.raises(ValueError, match="magic"):
            detect_packet_type(b"\xFF\xFF\xFF\xFF\x00\x00")

    def test_deserialize_any_metadata(self):
        raw = _make_metadata().serialize()
        pkt = deserialize_any(raw)
        assert isinstance(pkt, MetadataPacket)

    def test_deserialize_any_data(self):
        raw = _make_data().serialize()
        pkt = deserialize_any(raw)
        assert isinstance(pkt, DataPacket)

    def test_deserialize_any_ack(self):
        raw = _make_ack().serialize()
        pkt = deserialize_any(raw)
        assert isinstance(pkt, AckPacket)


# ---------------------------------------------------------------------------
# TransferMode helpers
# ---------------------------------------------------------------------------

class TestTransferMode:
    def test_name_lookup(self):
        assert TransferMode.name(0) == "live"
        assert TransferMode.name(1) == "secure"
        assert TransferMode.name(2) == "video"

    def test_from_name(self):
        assert TransferMode.from_name("live")   == TransferMode.LIVE
        assert TransferMode.from_name("SECURE") == TransferMode.SECURE

    def test_unknown_name_raises(self):
        with pytest.raises(ValueError):
            TransferMode.from_name("bluetooth")
