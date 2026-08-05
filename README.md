# QR Transfer (QFTP)

A professional, production-ready desktop application that transfers **any type of file or folder** using optical QR codes—completely offline and secure.

No WiFi. No Bluetooth. No USB drives. Just your screen and a webcam.

## Features

- **Any File, Any Folder:** Transfer photos, documents, ZIP archives, and even entire nested directories effortlessly. 
- **Three Transfer Modes:**
  - **Live Mode:** Fast, continuous stream of QR codes for quick transfers.
  - **Secure Mode:** Military-grade bidirectional Stop-and-Wait ARQ protocol. Guarantees 100% data integrity even in poor lighting, using your webcam to flash ACKs back to the sender.
  - **Video Mode:** Encodes your files into a standalone `.mp4` video. Send the video over any chat app (WhatsApp, Discord) and decode it later!
- **Automatic Compression:** Transparently compresses files (ZSTD/LZ4) and packages folders before transfer.
- **Built-in Tools:**
  - **QR Studio:** Generate, preview, and export custom QR codes.
  - **Simulator & Benchmarker:** Visualize the packet-level transfer process and benchmark encoding/decoding speeds.
  - **Transfer History:** Built-in SQLite database tracking every successful and failed transfer.
- **Beautiful UI:** Polished Dark/Light mode PySide6 interface.

## Quick Start

### Installation
1. Clone the repository.
2. Create and activate a Python 3.11+ virtual environment.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Usage
Run the application:
```bash
python -m app.main
```

## Architecture

QR Transfer is built with a strictly modular architecture ensuring maximum testability and maintainability.
Read the architectural details in the [Docs](docs/Architecture.md).

- **UI Layer:** PySide6 interface entirely separated from business logic.
- **Protocol Layer:** Live and Secure ARQ implementations managing `TransferSession`s.
- **Packet Layer:** Custom binary protocol with `QFTP` magic headers and CRC32 checksums.
- **Workers:** Qt QThreads handling all computationally intensive tasks.

## Documentation

- [Architecture Guide](docs/Architecture.md)
- [Protocol Mechanics](docs/Protocol.md)
- [Packet Format](docs/PacketFormat.md)
- [Developer Guide](docs/DeveloperGuide.md)
- [Benchmark Guide](docs/BenchmarkGuide.md)
- [Contributing](docs/Contributing.md)

## License
MIT License. See `LICENSE` for more information.
