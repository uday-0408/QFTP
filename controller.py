"""
controller.py

Coordinates encoder, decoder and protocol.
"""

from config import MODE
from protocol import TransferProtocol

class Controller:
    def __init__(self):
        self.protocol = TransferProtocol(MODE)

    def run(self):
        raise NotImplementedError
