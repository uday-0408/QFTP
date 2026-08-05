# Developer Guide

## Environment Setup
QR Transfer was built in a strict Python environment.

1. Create a virtual environment using `python -m venv virtual_environment`
2. Activate it.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Key Technologies
- **UI:** PySide6 (Qt for Python).
- **QR Encoding:** `segno`
- **QR Decoding:** `opencv-python` (primary), `pyzbar` (fallback).
- **Compression:** `zstandard`, `lz4`.
- **Testing:** `pytest`, `pytest-cov`.

## Testing
Run all 201 automated tests with:
```bash
pytest app/tests/ -v
```

## Adding a New Transport Mode
To add a new transfer mode (e.g. WiFi Direct fallback):
1. Create a new file in `app/core/protocol/transports/`.
2. Implement the `BaseTransport` interface.
3. Create a new `Protocol` subclass in `app/core/protocol/`.
4. Update `app/config/settings.py` to add your mode to `TransferMode`.
5. Add a UI Page and Worker thread mirroring the `Live` or `Secure` mode pattern.
