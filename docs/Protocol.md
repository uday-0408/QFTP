# QR Transfer Protocol

## Live Protocol (Unidirectional)
The `LiveProtocol` is a fast, unidirectional stream where the Sender blasts QR codes continuously, and the Receiver decodes whatever it catches.
1. The Sender starts by generating a `MetadataPacket` describing the file, total chunks, and file size. It displays this for a short burst.
2. The Sender then continuously iterates through all `DataPacket`s, looping back to the beginning when it reaches the end.
3. The Receiver intercepts frames, reads the metadata, and collects data packets.
4. If a packet is missed, the receiver simply waits for it to come around in the next loop.
5. The transfer automatically ends on the Receiver side when all unique sequence numbers are captured. The sender must be manually stopped.

## Secure Protocol (Bidirectional Stop-and-Wait ARQ)
The `SecureProtocol` uses a Stop-and-Wait Automatic Repeat-reQuest (ARQ) implementation to guarantee reliability over lossy optical mediums.
1. **Sender:** Encodes and displays a `MetadataPacket`. It enters a timeout loop.
2. **Receiver:** Decodes the `MetadataPacket`. It generates an `AckPacket` acknowledging Sequence `-1` (Metadata). The Receiver flashes this ACK QR code on its own screen.
3. **Sender:** Uses its webcam to read the ACK from the Receiver. Upon successfully reading ACK `-1`, the Sender proceeds to `DataPacket 0`.
4. **Data Loop:** The Sender displays `DataPacket N`. The Receiver reads it and flashes `AckPacket N`. The Sender reads the ACK and proceeds to `DataPacket N+1`.
5. **Timeouts:** If the Sender does not receive an ACK within the configured timeout (e.g. 5 seconds), it simply re-displays the current packet. 
6. This bidirectional handshake ensures 100% data integrity without the infinite looping of Live mode.

## Video Protocol
The Video protocol writes a `MetadataPacket` frame at the very beginning of the MP4 file for several seconds. 
It then writes each `DataPacket` frame in sequence for the configured duration (based on FPS and duplicate frame count). 
Since it operates offline, the video simply holds every packet long enough to be easily paused and scanned.
