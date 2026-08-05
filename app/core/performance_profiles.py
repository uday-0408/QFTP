"""
Performance profiles for QR Transfer.

Predefined settings bundles that automatically configure chunk size, QR
version, error correction, FPS, duplicate frames, and compression for
common use cases.

Profiles
    MAX_SPEED       Highest throughput. QR v25/L, LZ4, 60 FPS.
                    For stable, controlled environments (e.g. two phones on a
                    table with good lighting).

    BALANCED        Good mix of speed and reliability. QR v15/M, ZSTD, 30 FPS.
                    For most everyday use cases.

    MAX_RELIABILITY Maximum error correction and frame redundancy.
                    QR v10/H, ZSTD, 15 FPS, 5 duplicate frames.
                    For noisy environments, projectors, or low-quality cameras.

    CUSTOM          User-defined. Selecting any profile then changing a
                    setting automatically switches to CUSTOM.

Usage::

    pm = PerformanceProfileManager()
    profile = pm.get(ProfileType.BALANCED)
    print(profile.chunk_size)   # 383
"""

from dataclasses import dataclass
from enum import Enum

from app.core.adaptive_chunk import AdaptiveChunkCalculator


class ProfileType(Enum):
    """Predefined performance profile identifiers."""
    MAX_SPEED       = "max_speed"
    BALANCED        = "balanced"
    MAX_RELIABILITY = "max_reliability"
    CUSTOM          = "custom"


@dataclass(frozen=True)
class PerformanceProfile:
    """
    Immutable bundle of transfer-related settings.

    All numeric values are pre-calculated so that ``chunk_size`` always fits
    inside the specified QR version / error-correction combination.

    Attributes:
        name:             Profile identifier.
        chunk_size:       DataPacket payload bytes.
        qr_version:       QR code version (1–40).
        error_correction: EC level ("L", "M", "Q", "H").
        fps:              Target frames per second for live / video mode.
        duplicate_frames: How many times each QR frame is repeated in video.
        compression:      Compression method name ("none", "zstd", "lz4").
        description:      Human-readable summary of the profile's intent.
    """
    name:             ProfileType
    chunk_size:       int
    qr_version:       int
    error_correction: str
    fps:              int
    duplicate_frames: int
    compression:      str
    description:      str


# ---------------------------------------------------------------------------
# Profile factory — uses AdaptiveChunkCalculator so values always match the
# QR capacity table
# ---------------------------------------------------------------------------

def _build_profiles() -> dict[ProfileType, PerformanceProfile]:
    """Build the standard profile map at module import time."""
    calc = AdaptiveChunkCalculator()

    return {
        ProfileType.MAX_SPEED: PerformanceProfile(
            name             = ProfileType.MAX_SPEED,
            chunk_size       = calc.optimal_chunk(25, "L"),  # 1244 B
            qr_version       = 25,
            error_correction = "L",
            fps              = 60,
            duplicate_frames = 1,
            compression      = "lz4",
            description      = (
                "Highest throughput. QR v25/L, LZ4 compression, 60 FPS. "
                "Best for stable, well-lit environments with close-range cameras."
            ),
        ),
        ProfileType.BALANCED: PerformanceProfile(
            name             = ProfileType.BALANCED,
            chunk_size       = calc.optimal_chunk(15, "M"),  # 383 B
            qr_version       = 15,
            error_correction = "M",
            fps              = 30,
            duplicate_frames = 2,
            compression      = "zstd",
            description      = (
                "Balanced speed and reliability. QR v15/M, ZSTD, 30 FPS. "
                "Suitable for most everyday transfers."
            ),
        ),
        ProfileType.MAX_RELIABILITY: PerformanceProfile(
            name             = ProfileType.MAX_RELIABILITY,
            chunk_size       = calc.optimal_chunk(10, "H"),  # 90 B
            qr_version       = 10,
            error_correction = "H",
            fps              = 15,
            duplicate_frames = 5,
            compression      = "zstd",
            description      = (
                "Maximum reliability. QR v10/H, 5× frame duplication, 15 FPS. "
                "For noisy environments, projectors, or low-quality cameras."
            ),
        ),
        ProfileType.CUSTOM: PerformanceProfile(
            name             = ProfileType.CUSTOM,
            chunk_size       = calc.optimal_chunk(15, "M"),  # same as BALANCED default
            qr_version       = 15,
            error_correction = "M",
            fps              = 30,
            duplicate_frames = 2,
            compression      = "zstd",
            description      = "User-defined settings. Automatically selected when any setting is manually overridden.",
        ),
    }


PROFILES: dict[ProfileType, PerformanceProfile] = _build_profiles()


class PerformanceProfileManager:
    """
    Manage performance profiles and resolve settings.

    Provides convenient access to predefined profiles and helpers for
    updating CUSTOM settings when the user manually adjusts a value.
    """

    # ------------------------------------------------------------------
    def get(self, profile_type: ProfileType) -> PerformanceProfile:
        """
        Retrieve a profile by type.

        Args:
            profile_type: The profile to retrieve.

        Returns:
            The corresponding ``PerformanceProfile``.
        """
        return PROFILES[profile_type]

    # ------------------------------------------------------------------
    def all_profiles(self) -> list[PerformanceProfile]:
        """
        Return all profiles in display order (excluding CUSTOM).

        Returns:
            List of ``PerformanceProfile`` instances.
        """
        return [
            PROFILES[ProfileType.MAX_SPEED],
            PROFILES[ProfileType.BALANCED],
            PROFILES[ProfileType.MAX_RELIABILITY],
        ]

    # ------------------------------------------------------------------
    def detect_type(self, chunk_size: int, qr_version: int, ec: str) -> ProfileType:
        """
        Detect whether current settings match a predefined profile.

        Args:
            chunk_size:  Current chunk size.
            qr_version:  Current QR version.
            ec:          Current error-correction level.

        Returns:
            Matching ``ProfileType``, or ``CUSTOM`` if no match.
        """
        for ptype, profile in PROFILES.items():
            if ptype == ProfileType.CUSTOM:
                continue
            if (profile.chunk_size == chunk_size
                    and profile.qr_version == qr_version
                    and profile.error_correction.upper() == ec.upper()):
                return ptype
        return ProfileType.CUSTOM

    # ------------------------------------------------------------------
    def update_custom(
        self,
        chunk_size: int,
        qr_version: int,
        error_correction: str,
        fps: int,
        duplicate_frames: int,
        compression: str,
    ) -> PerformanceProfile:
        """
        Update the CUSTOM profile with new values.

        Args:
            chunk_size:        New chunk size in bytes.
            qr_version:        New QR version.
            error_correction:  New EC level.
            fps:               New target FPS.
            duplicate_frames:  New duplicate frame count.
            compression:       New compression method name.

        Returns:
            The updated CUSTOM ``PerformanceProfile``.
        """
        custom = PerformanceProfile(
            name             = ProfileType.CUSTOM,
            chunk_size       = chunk_size,
            qr_version       = qr_version,
            error_correction = error_correction,
            fps              = fps,
            duplicate_frames = duplicate_frames,
            compression      = compression,
            description      = "User-defined settings.",
        )
        PROFILES[ProfileType.CUSTOM] = custom
        return custom
