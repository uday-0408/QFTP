"""
protocol.py

Transfer modes:
- Simple
- Secure ACK
"""

class TransferProtocol:
    def __init__(self, mode="simple"):
        self.mode = mode

    def send(self):
        raise NotImplementedError

    def receive(self):
        raise NotImplementedError

    def acknowledge(self):
        raise NotImplementedError
