"""Tests for Compressor (app/core/compressor.py)."""

import pytest

from app.core.compressor import CompressionError, CompressionMethod, Compressor


SAMPLE_DATA = b"Hello, QR Transfer! " * 200  # compressible data


class TestCompressionNone:
    def test_compress_passthrough(self):
        c = Compressor()
        assert c.compress(SAMPLE_DATA, CompressionMethod.NONE) == SAMPLE_DATA

    def test_decompress_passthrough(self):
        c = Compressor()
        assert c.decompress(SAMPLE_DATA, CompressionMethod.NONE) == SAMPLE_DATA

    def test_empty_data(self):
        c = Compressor()
        assert c.compress(b"", CompressionMethod.NONE) == b""
        assert c.decompress(b"", CompressionMethod.NONE) == b""


class TestCompressionZSTD:
    def test_round_trip(self):
        c = Compressor()
        compressed = c.compress(SAMPLE_DATA, CompressionMethod.ZSTD)
        decompressed = c.decompress(compressed, CompressionMethod.ZSTD)
        assert decompressed == SAMPLE_DATA

    def test_compresses_data(self):
        c = Compressor()
        compressed = c.compress(SAMPLE_DATA, CompressionMethod.ZSTD)
        assert len(compressed) < len(SAMPLE_DATA)

    def test_empty_data(self):
        c = Compressor()
        compressed = c.compress(b"", CompressionMethod.ZSTD)
        assert c.decompress(compressed, CompressionMethod.ZSTD) == b""

    def test_binary_data(self):
        data = bytes(range(256)) * 100
        c = Compressor()
        recovered = c.decompress(c.compress(data, CompressionMethod.ZSTD), CompressionMethod.ZSTD)
        assert recovered == data

    def test_zstd_level_3(self):
        c = Compressor(zstd_level=3)
        compressed = c.compress(SAMPLE_DATA, CompressionMethod.ZSTD)
        assert c.decompress(compressed, CompressionMethod.ZSTD) == SAMPLE_DATA


class TestCompressionLZ4:
    def test_round_trip(self):
        c = Compressor()
        compressed = c.compress(SAMPLE_DATA, CompressionMethod.LZ4)
        decompressed = c.decompress(compressed, CompressionMethod.LZ4)
        assert decompressed == SAMPLE_DATA

    def test_compresses_data(self):
        c = Compressor()
        compressed = c.compress(SAMPLE_DATA, CompressionMethod.LZ4)
        assert len(compressed) < len(SAMPLE_DATA)

    def test_binary_data(self):
        data = bytes(range(256)) * 100
        c = Compressor()
        recovered = c.decompress(c.compress(data, CompressionMethod.LZ4), CompressionMethod.LZ4)
        assert recovered == data


class TestEstimateRatio:
    def test_none_returns_one(self):
        c = Compressor()
        assert c.estimate_ratio(SAMPLE_DATA, CompressionMethod.NONE) == 1.0

    def test_empty_returns_one(self):
        c = Compressor()
        assert c.estimate_ratio(b"", CompressionMethod.ZSTD) == 1.0

    def test_zstd_ratio_less_than_one(self):
        c = Compressor()
        ratio = c.estimate_ratio(SAMPLE_DATA, CompressionMethod.ZSTD)
        assert ratio < 1.0

    def test_lz4_ratio_less_than_one(self):
        c = Compressor()
        ratio = c.estimate_ratio(SAMPLE_DATA, CompressionMethod.LZ4)
        assert ratio < 1.0


class TestBestMethod:
    def test_returns_compression_method(self):
        c = Compressor()
        method = c.best_method(SAMPLE_DATA)
        assert isinstance(method, CompressionMethod)

    def test_incompressible_data_allows_none(self):
        # Random-ish data (high entropy) may not compress well
        import os
        data = os.urandom(1000)
        c = Compressor()
        method = c.best_method(data)
        # Just check it returns a valid method
        assert isinstance(method, CompressionMethod)
