# Benchmark Guide

QR Transfer includes built-in automated benchmarking tools for developers to measure the encoding and decoding speeds of various configurations.

## The Benchmarker
Located in `app/core/benchmarker.py`, the `Benchmarker` bypasses the optical medium entirely (no camera or screen needed) and encodes/decodes payloads in memory using numpy arrays.

It tests:
- Different Payload Sizes (e.g., 256B, 1024B, 4096B)
- Different QR Versions (e.g., V10, V20, V40)
- Different Error Correction Levels (L, M, Q, H)

## Running via UI
1. Launch the application.
2. Navigate to the `Benchmark` tab on the sidebar.
3. Click "Start Benchmark".
4. The system will iterate through predefined combinations and output average encode/decode times in milliseconds.

## Running via Code
```python
from app.core.benchmarker import Benchmarker

bench = Benchmarker()
results = bench.run_suite(
    payload_sizes=[256, 1024, 2048],
    versions=[15, 30],
    ec_levels=["L", "Q"]
)

for res in results:
    print(f"Payload: {res.payload_size}B | Version: {res.qr_version} | Encode: {res.encode_time_ms:.1f}ms | Decode: {res.decode_time_ms:.1f}ms")
```

## Insights
- **OpenCV** decoding scales roughly O(N^2) with the physical resolution of the QR code, but its sub-pixel alignment makes it extremely robust.
- **Segno** encoding is extremely fast and rarely the bottleneck.
- Higher Error Correction (H) reduces chunk capacity significantly, requiring more packets, which increases overhead. Profile accordingly!
