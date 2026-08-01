# QR Transfer Architecture

## Overview
QR Transfer is a professional, multi-layered desktop application designed to securely and reliably transfer any type of file (or folder) entirely through optical QR codes. It supports three primary operational modes:
1. **Live Mode:** Fast, one-way stream of QR codes displayed on the sender's screen and scanned by the receiver's webcam.
2. **Secure Mode:** Reliable, two-way transfer using Stop-and-Wait ARQ. The receiver flashes ACK QR codes back to the sender to guarantee perfect transmission.
3. **Video Mode:** Encodes the file into a standalone MP4 video of QR codes, which can be sent over any chat app or physical medium and decoded later.

## Architectural Layers

To ensure modularity and testability, the application is divided into strictly separated layers:

### 1. UI Layer (PySide6)
Located in `app/ui/`. Responsible entirely for user interaction, visual states, and navigation. 
- It never handles chunking, bytes, or packet serialization. 
- All intensive tasks are offloaded to `app/workers/`.

### 2. Worker Layer (QThread)
Located in `app/workers/`. Bridging layer that handles concurrency. 
- Prevents the UI from freezing during intensive QR encoding/decoding.
- Connects the Protocol Layer to the UI via Qt Signals and Slots.

### 3. Protocol Layer (The Brain)
Located in `app/core/protocol/`. Contains the business logic of how transfers operate.
- **TransferSession:** Tracks which packets have been received, manages state, and detects completion.
- **Protocols (`LiveProtocol`, `SecureProtocol`):** Implements the logic. Live mode blindly sends chunks; Secure mode waits for ACKs and manages timeouts.
- **Transports (`LiveQRTransport`, `SecureQRTransport`):** Abstracts the hardware (screen and webcam) into simple `send_frame` and `on_frame_received` hooks. Protocols don't know they are using a screen—they just pass data to the Transport.

### 4. Packet Layer (The Data)
Located in `app/core/packet.py`. 
- Handles structuring binary chunks into network packets (`DataPacket`, `MetadataPacket`, `AckPacket`).
- Injects a magical header (`QFTP`), CRC32 checksums for integrity, sequence numbers, and dynamic payloads.
- Automatically serializes and deserializes bytes.

### 5. Utilities Layer
Located in `app/core/`.
- **Compressor:** Automatically compresses chunks (LZ4, ZSTD) before generation.
- **Chunker:** Splits files and generates `FileMetadata`.
- **FolderPacker:** Compresses folders into temporary ZIPs for transfer.
- **QRGenerator / QRReader:** Wraps `segno`, `opencv`, and `pyzbar` for robust encoding and decoding. OpenCV is the primary reader, while pyzbar serves as a fallback.
