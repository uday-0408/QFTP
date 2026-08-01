"""
Shared helper functions.
"""

import hashlib
import zlib

def sha256(data: bytes):
    return hashlib.sha256(data).hexdigest()

def crc32(data: bytes):
    return zlib.crc32(data) & 0xffffffff
