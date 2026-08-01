"""
QR Transfer core library.

Exports all public classes and functions from the core layer for convenient
importing throughout the application.

Usage::

    from app.core import (
        PacketFlags, MetadataPacket, DataPacket, AckPacket,
        FileMetadata, FileChunker, Compressor, CompressionMethod,
        AdaptiveChunkCalculator, PerformanceProfileManager,
    )
"""

# Flags
from app.core.flags import PacketFlags

# Integrity
from app.core.integrity import (
    compute_crc32,
    compute_sha256,
    compute_sha256_stream,
    verify_file_sha256,
)

# Packets
from app.core.packet import (
    MAGIC,
    PROTOCOL_VERSION,
    TransferMode,
    MetadataPacket,
    DataPacket,
    AckPacket,
    AnyPacket,
    detect_packet_type,
    deserialize_any,
)

# File layer
from app.core.chunker import FileMetadata, FileChunker
from app.core.folder_packer import FolderPacker
from app.core.compressor import Compressor, CompressionMethod, CompressionError
from app.core.encryptor import Encryptor, EncryptionMethod, EncryptionError

# Adaptive chunk
from app.core.adaptive_chunk import AdaptiveChunkCalculator, QR_BINARY_CAPACITY

# Performance profiles
from app.core.performance_profiles import (
    PerformanceProfile,
    PerformanceProfileManager,
    ProfileType,
    PROFILES,
)

# Protocol layer (sub-package)
from app.core.protocol import (
    TransferProtocol,
    Transport,
    TransportRegistry,
    TransferSession,
    SessionManager,
    SessionStatus,
    AckManager,
    AckTimeoutError,
    RetryManager,
    RetryExhaustedError,
)

__all__ = [
    # Flags
    "PacketFlags",
    # Integrity
    "compute_crc32", "compute_sha256", "compute_sha256_stream", "verify_file_sha256",
    # Packets
    "MAGIC", "PROTOCOL_VERSION", "TransferMode",
    "MetadataPacket", "DataPacket", "AckPacket", "AnyPacket",
    "detect_packet_type", "deserialize_any",
    # File layer
    "FileMetadata", "FileChunker", "FolderPacker",
    "Compressor", "CompressionMethod", "CompressionError",
    "Encryptor", "EncryptionMethod", "EncryptionError",
    # Adaptive chunk
    "AdaptiveChunkCalculator", "QR_BINARY_CAPACITY",
    # Profiles
    "PerformanceProfile", "PerformanceProfileManager", "ProfileType", "PROFILES",
    # Protocol
    "TransferProtocol", "Transport", "TransportRegistry",
    "TransferSession", "SessionManager", "SessionStatus",
    "AckManager", "AckTimeoutError",
    "RetryManager", "RetryExhaustedError",
]
