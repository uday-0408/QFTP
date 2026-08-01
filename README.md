# QR Transfer Template

This project is a modular template for a QR-based file transfer system.

Modules:
- config.py: configuration values
- encoder.py: file -> packets -> QR payloads
- decoder.py: QR payloads -> packets
- protocol.py: transfer logic (Simple / Secure ACK)
- controller.py: orchestrates sender/receiver
- sender.py: sender entry point
- receiver.py: receiver entry point
- utils.py: shared helpers

The files contain documented skeletons ready for implementation.
