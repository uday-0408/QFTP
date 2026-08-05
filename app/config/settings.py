"""
Configuration management for QR Transfer application.

All configurable values are centralised here following the Single
Responsibility Principle.  This module is the single source of truth for
every application setting — nothing is hardcoded elsewhere.

Settings can be persisted to / loaded from a JSON file at:
    ``<output_folder>/settings.json``
"""

import json
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class TransferMode(Enum):
    """Supported transfer modes for file transmission."""
    LIVE   = "live"
    SECURE = "secure"
    VIDEO  = "video"


class QRErrorCorrection(Enum):
    """QR code error correction levels (ISO/IEC 18004)."""
    L = "L"   # ~7% correction  — highest capacity
    M = "M"   # ~15% correction — recommended default
    Q = "Q"   # ~25% correction
    H = "H"   # ~30% correction — highest reliability


class Theme(Enum):
    """Application theme options."""
    DARK  = "dark"
    LIGHT = "light"


class CompressionSetting(Enum):
    """Compression method options (mirrors core.compressor.CompressionMethod)."""
    NONE = "none"
    ZSTD = "zstd"
    LZ4  = "lz4"


class PerformanceProfileSetting(Enum):
    """Active performance profile."""
    MAX_SPEED       = "max_speed"
    BALANCED        = "balanced"
    MAX_RELIABILITY = "max_reliability"
    CUSTOM          = "custom"


# ---------------------------------------------------------------------------
# Sub-settings dataclasses
# ---------------------------------------------------------------------------

@dataclass
class QRSettings:
    """QR code generation settings."""
    version:          int              = 15            # QR version (1-40); 0 = auto
    auto_version:     bool             = True          # Auto-select version from chunk size
    error_correction: QRErrorCorrection = QRErrorCorrection.M
    box_size:         int              = 10            # Pixels per QR module
    border:           int              = 4             # Border modules


@dataclass
class VideoSettings:
    """Video transfer mode settings."""
    fps:              int              = 30
    resolution:       tuple            = (1280, 720)
    codec:            str              = "mp4v"        # mp4v for MP4, MJPEG for AVI
    duplicate_frames: int              = 2             # Repeat each QR frame N times
    qr_size:          int              = 600           # QR display size in video (pixels)


@dataclass
class SecureSettings:
    """Secure transfer mode (Stop-and-Wait ACK) settings."""
    ack_timeout:  float = 5.0    # Seconds to wait for ACK
    retry_count:  int   = 3      # Max retries before failure
    use_backoff:  bool  = False  # Exponential backoff between retries
    chunk_size:   int   = 383    # Bytes per packet payload (overridden by profile)


@dataclass
class CompressionSettings:
    """Compression layer settings."""
    method:     CompressionSetting = CompressionSetting.ZSTD
    zstd_level: int                = 3   # Zstandard level (1 = fast, 22 = best)


# ---------------------------------------------------------------------------
# Main application configuration
# ---------------------------------------------------------------------------

@dataclass
class ApplicationConfig:
    """
    Central application configuration.

    All settings are defined here and persisted as JSON.
    Use ``get_config()`` to access the global singleton.
    Use ``save_config()`` / ``load_config()`` for persistence.

    Attributes:
        app_name:           Application display name.
        app_version:        Semantic version string.
        transfer_mode:      Active transfer mode.
        chunk_size:         Default payload bytes per DataPacket.
        auto_chunk_size:    Auto-calculate chunk size from QR settings.
        camera_index:       Default camera device index.
        theme:              UI colour theme.
        active_profile:     Active performance profile.
        qr:                 QR generation sub-settings.
        video:              Video mode sub-settings.
        secure:             Secure mode sub-settings.
        compression:        Compression sub-settings.
        output_folder:      Directory for received files.
        sessions_folder:    Directory for session persistence files.
        history_file:       Path to the transfer history JSON file.
        log_level:          Loguru logging level string.
        logs_folder:        Directory for log files.
    """

    # Application info
    app_name:    str = "QR Transfer"
    app_version: str = "1.0.0"

    # Transfer settings
    transfer_mode:   TransferMode = TransferMode.LIVE
    chunk_size:      int          = 383    # Matches BALANCED profile default
    auto_chunk_size: bool         = True   # Auto-calculate from QR settings

    # Camera
    camera_index: int = 0

    # Theme
    theme: Theme = Theme.DARK

    # Performance profile
    active_profile: PerformanceProfileSetting = PerformanceProfileSetting.BALANCED

    # Sub-settings (use field() to avoid dataclass mutable default issues)
    qr:          QRSettings          = field(default_factory=QRSettings)
    video:       VideoSettings       = field(default_factory=VideoSettings)
    secure:      SecureSettings      = field(default_factory=SecureSettings)
    compression: CompressionSettings = field(default_factory=CompressionSettings)

    # Output paths
    output_folder:   Path = field(default_factory=lambda: Path.home() / "QRTransfer")
    sessions_folder: Path = field(default_factory=lambda: Path.home() / "QRTransfer" / ".sessions")
    history_file:    Path = field(default_factory=lambda: Path.home() / "QRTransfer" / "history.json")

    # Logging
    log_level:   str  = "INFO"
    logs_folder: Path = field(default_factory=lambda: Path.home() / "QRTransfer" / "logs")

    # ------------------------------------------------------------------
    def __post_init__(self) -> None:
        """Ensure all required directories exist."""
        self.output_folder.mkdir(parents=True, exist_ok=True)
        self.sessions_folder.mkdir(parents=True, exist_ok=True)
        self.logs_folder.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Getters / setters
    # ------------------------------------------------------------------

    def get_qr_version(self) -> int:
        """Return current QR version setting."""
        return self.qr.version

    def set_qr_version(self, version: int) -> None:
        """
        Set QR version with validation.

        Args:
            version: Version number (1–40, or 0 for auto).

        Raises:
            ValueError: If version is out of valid range.
        """
        if version == 0 or (1 <= version <= 40):
            self.qr.version = version
        else:
            raise ValueError("QR version must be 1–40 (or 0 for auto)")

    def get_transfer_mode(self) -> TransferMode:
        """Return current transfer mode."""
        return self.transfer_mode

    def set_transfer_mode(self, mode: TransferMode) -> None:
        """Set transfer mode."""
        if not isinstance(mode, TransferMode):
            raise ValueError(f"Invalid transfer mode: {mode!r}")
        self.transfer_mode = mode

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        """Export configuration as a JSON-compatible dictionary."""
        return {
            "app_name":        self.app_name,
            "app_version":     self.app_version,
            "transfer_mode":   self.transfer_mode.value,
            "chunk_size":      self.chunk_size,
            "auto_chunk_size": self.auto_chunk_size,
            "camera_index":    self.camera_index,
            "theme":           self.theme.value,
            "active_profile":  self.active_profile.value,
            "qr": {
                "version":          self.qr.version,
                "auto_version":     self.qr.auto_version,
                "error_correction": self.qr.error_correction.value,
                "box_size":         self.qr.box_size,
                "border":           self.qr.border,
            },
            "video": {
                "fps":              self.video.fps,
                "resolution":       list(self.video.resolution),
                "codec":            self.video.codec,
                "duplicate_frames": self.video.duplicate_frames,
                "qr_size":          self.video.qr_size,
            },
            "secure": {
                "ack_timeout":  self.secure.ack_timeout,
                "retry_count":  self.secure.retry_count,
                "use_backoff":  self.secure.use_backoff,
                "chunk_size":   self.secure.chunk_size,
            },
            "compression": {
                "method":     self.compression.method.value,
                "zstd_level": self.compression.zstd_level,
            },
            "output_folder":   str(self.output_folder),
            "sessions_folder": str(self.sessions_folder),
            "history_file":    str(self.history_file),
            "log_level":       self.log_level,
            "logs_folder":     str(self.logs_folder),
        }

    def save(self, path: Optional[Path] = None) -> None:
        """
        Persist current configuration to a JSON file.

        Args:
            path: Target file path. Defaults to ``<output_folder>/settings.json``.
        """
        target = path or (self.output_folder / "settings.json")
        target.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "ApplicationConfig":
        """
        Load configuration from a JSON file produced by ``save()``.

        Missing or unknown keys are silently ignored (uses defaults).

        Args:
            path: Path to the settings JSON file.

        Returns:
            Populated ``ApplicationConfig`` instance.
        """
        raw: dict = json.loads(path.read_text(encoding="utf-8"))
        cfg = cls()

        cfg.transfer_mode   = TransferMode(raw.get("transfer_mode", "live"))
        cfg.chunk_size      = raw.get("chunk_size", cfg.chunk_size)
        cfg.auto_chunk_size = raw.get("auto_chunk_size", cfg.auto_chunk_size)
        cfg.camera_index    = raw.get("camera_index", cfg.camera_index)
        cfg.theme           = Theme(raw.get("theme", "dark"))
        cfg.active_profile  = PerformanceProfileSetting(
            raw.get("active_profile", "balanced")
        )
        cfg.log_level       = raw.get("log_level", cfg.log_level)

        if "qr" in raw:
            q = raw["qr"]
            cfg.qr.version          = q.get("version", cfg.qr.version)
            cfg.qr.auto_version     = q.get("auto_version", cfg.qr.auto_version)
            cfg.qr.error_correction = QRErrorCorrection(
                q.get("error_correction", cfg.qr.error_correction.value)
            )
            cfg.qr.box_size         = q.get("box_size", cfg.qr.box_size)
            cfg.qr.border           = q.get("border", cfg.qr.border)

        if "video" in raw:
            v = raw["video"]
            cfg.video.fps              = v.get("fps", cfg.video.fps)
            res = v.get("resolution", list(cfg.video.resolution))
            cfg.video.resolution       = (res[0], res[1])
            cfg.video.codec            = v.get("codec", cfg.video.codec)
            cfg.video.duplicate_frames = v.get("duplicate_frames", cfg.video.duplicate_frames)
            cfg.video.qr_size          = v.get("qr_size", cfg.video.qr_size)

        if "secure" in raw:
            s = raw["secure"]
            cfg.secure.ack_timeout  = s.get("ack_timeout", cfg.secure.ack_timeout)
            cfg.secure.retry_count  = s.get("retry_count", cfg.secure.retry_count)
            cfg.secure.use_backoff  = s.get("use_backoff", cfg.secure.use_backoff)
            cfg.secure.chunk_size   = s.get("chunk_size", cfg.secure.chunk_size)

        if "compression" in raw:
            c = raw["compression"]
            cfg.compression.method     = CompressionSetting(
                c.get("method", cfg.compression.method.value)
            )
            cfg.compression.zstd_level = c.get("zstd_level", cfg.compression.zstd_level)

        if "output_folder" in raw:
            cfg.output_folder   = Path(raw["output_folder"])
        if "sessions_folder" in raw:
            cfg.sessions_folder = Path(raw["sessions_folder"])
        if "history_file" in raw:
            cfg.history_file    = Path(raw["history_file"])
        if "logs_folder" in raw:
            cfg.logs_folder     = Path(raw["logs_folder"])

        # Recreate directories in case paths changed
        cfg.__post_init__()
        return cfg


# ---------------------------------------------------------------------------
# Global singleton
# ---------------------------------------------------------------------------

_config: Optional[ApplicationConfig] = None


def get_config() -> ApplicationConfig:
    """
    Return the global ``ApplicationConfig`` singleton.

    Attempts to load ``settings.json`` from the default output folder on
    first call.  Falls back to defaults if the file does not exist.

    Returns:
        The global ``ApplicationConfig`` instance.
    """
    global _config
    if _config is None:
        settings_path = Path.home() / "QRTransfer" / "settings.json"
        if settings_path.exists():
            try:
                _config = ApplicationConfig.load(settings_path)
            except Exception:
                _config = ApplicationConfig()
        else:
            _config = ApplicationConfig()
    return _config


def reset_config() -> None:
    """Reset the global configuration singleton (used in testing)."""
    global _config
    _config = None
