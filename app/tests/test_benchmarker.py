"""Tests for Benchmarker."""

from app.core.benchmarker import Benchmarker

def test_benchmarker_run():
    bench = Benchmarker()
    # Use very small payload to be fast
    results = bench.run_suite(payload_sizes=[10], versions=[1], ec_levels=["L"])
    
    assert len(results) == 1
    res = results[0]
    
    assert res.payload_size == 10
    assert res.qr_version == 1
    assert res.error_correction == "L"
    assert res.success is True
    assert res.encode_time_ms > 0
    assert res.decode_time_ms > 0
