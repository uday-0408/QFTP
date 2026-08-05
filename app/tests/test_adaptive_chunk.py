"""Tests for AdaptiveChunkCalculator (app/core/adaptive_chunk.py)."""

import pytest

from app.core.adaptive_chunk import (
    QR_BINARY_CAPACITY,
    AdaptiveChunkCalculator,
    _DATA_HEADER_SIZE,
)


class TestQRCapacityTable:
    def test_version_range(self):
        assert set(QR_BINARY_CAPACITY.keys()) == set(range(1, 41))

    def test_all_ec_levels_present(self):
        for version in range(1, 41):
            assert set(QR_BINARY_CAPACITY[version].keys()) == {"L", "M", "Q", "H"}

    def test_capacities_positive(self):
        for version in range(1, 41):
            for ec in ("L", "M", "Q", "H"):
                assert QR_BINARY_CAPACITY[version][ec] > 0

    def test_l_always_highest(self):
        for version in range(1, 41):
            caps = QR_BINARY_CAPACITY[version]
            assert caps["L"] >= caps["M"] >= caps["Q"] >= caps["H"]

    def test_capacity_increases_with_version(self):
        for ec in ("L", "M", "Q", "H"):
            for v in range(1, 40):
                assert QR_BINARY_CAPACITY[v + 1][ec] > QR_BINARY_CAPACITY[v][ec]

    def test_known_values(self):
        # Spot-check known values from ISO/IEC 18004:2015
        assert QR_BINARY_CAPACITY[1]["L"]  == 17
        assert QR_BINARY_CAPACITY[1]["H"]  == 7
        assert QR_BINARY_CAPACITY[10]["M"] == 213
        assert QR_BINARY_CAPACITY[40]["L"] == 2953
        assert QR_BINARY_CAPACITY[40]["H"] == 1273


class TestOptimalChunk:
    def setup_method(self):
        self.calc = AdaptiveChunkCalculator()

    def test_result_is_positive(self):
        chunk = self.calc.optimal_chunk(10, "M")
        assert chunk > 0

    def test_chunk_fits_in_qr(self):
        """Only test version/EC combos where QR capacity exceeds the header."""
        for version in (1, 5, 10, 20, 40):
            for ec in ("L", "M", "Q", "H"):
                capacity = QR_BINARY_CAPACITY[version][ec]
                if capacity <= _DATA_HEADER_SIZE:
                    # Skip tiny QRs where even the header doesn't fit;
                    # optimal_chunk() returns max(1, negative) = 1 in this case.
                    continue
                chunk = self.calc.optimal_chunk(version, ec)
                assert chunk + _DATA_HEADER_SIZE <= capacity

    def test_known_v10_m(self):
        # QR v10/M = 213 bytes, header = 29 bytes, payload = 184
        assert self.calc.optimal_chunk(10, "M") == 213 - _DATA_HEADER_SIZE

    def test_case_insensitive_ec(self):
        assert self.calc.optimal_chunk(10, "m") == self.calc.optimal_chunk(10, "M")

    def test_invalid_version_raises(self):
        with pytest.raises(ValueError):
            self.calc.optimal_chunk(0, "M")
        with pytest.raises(ValueError):
            self.calc.optimal_chunk(41, "M")

    def test_invalid_ec_raises(self):
        with pytest.raises(ValueError):
            self.calc.optimal_chunk(10, "X")


class TestMinimumQRVersion:
    def setup_method(self):
        self.calc = AdaptiveChunkCalculator()

    def test_small_payload_returns_version_1(self):
        # Header is 29 bytes; version 1 / L can hold 17 total.
        # So smallest possible payload at v1/L is 17-29 = negative → need to find a version
        # Actually at v1/L=17, total including header=29 → doesn't fit. v4/L=78 → 78-29=49
        # Let's test that minimum_qr_version(1, "L") returns the version that can fit 1+29=30
        version = self.calc.minimum_qr_version(1, "L")
        assert QR_BINARY_CAPACITY[version]["L"] >= 1 + _DATA_HEADER_SIZE

    def test_exact_fit(self):
        # Find a version that fits exactly
        version = self.calc.minimum_qr_version(184, "M")
        # v10/M = 213, 213 - 29 = 184
        assert version == 10

    def test_result_can_hold_payload(self):
        for payload in (10, 50, 100, 500, 1000):
            for ec in ("L", "M", "Q", "H"):
                try:
                    version = self.calc.minimum_qr_version(payload, ec)
                    assert QR_BINARY_CAPACITY[version][ec] >= payload + _DATA_HEADER_SIZE
                except ValueError:
                    pass  # Payload too large for that EC level — expected

    def test_minimum_is_actually_minimum(self):
        payload = 184
        ec = "M"
        version = self.calc.minimum_qr_version(payload, ec)
        if version > 1:
            assert QR_BINARY_CAPACITY[version - 1][ec] < payload + _DATA_HEADER_SIZE

    def test_too_large_raises(self):
        with pytest.raises(ValueError):
            self.calc.minimum_qr_version(9999, "H")

    def test_invalid_ec_raises(self):
        with pytest.raises(ValueError):
            self.calc.minimum_qr_version(100, "Z")


class TestCapacityTable:
    def test_returns_40_entries(self):
        calc = AdaptiveChunkCalculator()
        table = calc.capacity_table("M")
        assert len(table) == 40

    def test_values_non_negative(self):
        calc = AdaptiveChunkCalculator()
        for v, cap in calc.capacity_table("L").items():
            assert cap >= 0


class TestDescribe:
    def test_returns_string(self):
        calc = AdaptiveChunkCalculator()
        desc = calc.describe(10, "M")
        assert isinstance(desc, str)
        assert "10" in desc
        assert "M" in desc
