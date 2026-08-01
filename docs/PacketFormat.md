# Packet Format Specification

All QR codes in this application encapsulate raw binary bytes rather than strings. The encoding follows a strict binary protocol.

## Base Header (All Packets)
Every packet contains a standard 12-byte header:
- `magic` (4 bytes): `b"QFTP"`
- `version` (1 byte): `1`
- `type` (1 byte): Indicates packet type (`0=Metadata`, `1=Data`, `2=ACK`)
- `transfer_id` (4 bytes): CRC32 hash of the filename, used to uniquely identify the transfer session and prevent packet collision from old transfers.
- `crc32` (4 bytes): CRC32 checksum of the rest of the payload. Ensures data integrity and discards garbage QR scans.

## 1. Metadata Packet (Type 0)
Sent once at the start of the transfer.
- Base Header (12 bytes)
- `filename_len` (1 byte): Length of the filename.
- `filename` (Variable): UTF-8 encoded string of the original file name.
- `total_size` (8 bytes): The total byte size of the uncompressed file.
- `total_chunks` (4 bytes): The total number of data packets in this transfer.
- `is_folder` (1 byte): `1` if the transfer is a compressed folder, `0` otherwise.
- `original_folder_len` (1 byte): Length of the original folder name (if applicable).
- `original_folder_name` (Variable): UTF-8 string.

## 2. Data Packet (Type 1)
Sent for every chunk of the file.
- Base Header (12 bytes)
- `seq_num` (4 bytes): The zero-indexed sequence number of this chunk (0 to N-1).
- `payload_size` (4 bytes): The size of the payload bytes.
- `payload` (Variable): The actual file bytes for this chunk.

## 3. Ack Packet (Type 2)
Used exclusively in `Secure Mode`. Sent by the receiver back to the sender.
- Base Header (12 bytes)
- `ack_seq_num` (4 bytes): The sequence number being acknowledged. Metadata is acknowledged as `-1`.
