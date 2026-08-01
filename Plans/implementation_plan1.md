# QR Transfer — Final Implementation Plan (v3)

> **Status:** Ready for development. Phase 1 skeleton is complete and verified.
> **Python:** `C:\Users\HP\Uday\virtual_envirment\Scripts\python.exe` (3.11.9)
> **All dependencies confirmed working.**

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                          UI Layer                                │
│  Home · Sender · Receiver · Video · Studio · Benchmark          │
│  Simulator · History · Settings · Logs · About                  │
│  Workers: QThread wrappers — signals only, zero business logic   │
└──────────────────────────┬───────────────────────────────────────┘
                           │  Qt signals / slots
┌──────────────────────────▼───────────────────────────────────────┐
│                       Protocol Layer                             │
│  TransferProtocol (ABC) · TransferSession · SessionManager      │
│  AckManager · RetryManager · PerformanceProfileManager          │
│  State machine · Duplicate detection · Resume support           │
└──────────────────────────┬───────────────────────────────────────┘
                           │  Packet objects
┌──────────────────────────▼───────────────────────────────────────┐
│                        Packet Layer                              │
│  MetadataPacket (Pkt 0) · DataPacket (slim) · AckPacket         │
│  PacketFlags · PacketSerializer · CRC32 · Integrity             │
└──────────────────────────┬───────────────────────────────────────┘
                           │  raw bytes
┌──────────────────────────▼───────────────────────────────────────┐
│                         File Layer                               │
│  FolderPacker · FileChunker · Compressor · Encryptor (stub)     │
│  AdaptiveChunkCalculator · SHA256                                │
└──────────────────────────┬───────────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────────┐
│                  Plugin Transport Layer                          │
│  Transport (ABC) — registered via plugin discovery              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────────────┐ │
│  │ LiveQR   │  │SecureQR  │  │  Video   │  │  PNG Import/    │ │
│  │Transport │  │Transport │  │Transport │  │  Export         │ │
│  └──────────┘  └──────────┘  └──────────┘  └─────────────────┘ │
│  [Future: Bluetooth · USB · NFC · WebRTC · Serial]              │
└──────────────────────────────────────────────────────────────────┘
```

**Immutable architectural rules:**
- ❌ UI pages never import from `core/packet.py` directly
- ❌ Workers never contain conditional business logic
- ❌ `core/` never imports from `ui/` or `workers/`
- ✅ Workers receive pre-built protocol objects via dependency injection
- ✅ All cross-layer communication via Qt signals/slots or typed callbacks
- ✅ Every public symbol has type hints + docstrings
- ✅ Every configurable value lives only in `config/settings.py`
- ✅ New transports require only implementing `Transport` ABC — no other files modified

---

## Complete File Structure

```
qr-transfer/
├── main.py                                ✅ Done
├── requirements.txt                       ✅ (extend with new deps)
├── README.md                              ✅ (full rewrite in Phase 14)
├── docs/
│   ├── Architecture.md                    [NEW]
│   ├── Protocol.md                        [NEW]
│   ├── PacketFormat.md                    [NEW]
│   ├── DeveloperGuide.md                  [NEW]
│   ├── BenchmarkGuide.md                  [NEW]
│   └── Contributing.md                    [NEW]
└── app/
    ├── __init__.py                        ✅ Done
    ├── logger.py                          ✅ Done
    ├── config/
    │   ├── __init__.py                    ✅ Done
    │   └── settings.py                   ✅ Extend (profiles, compression, history)
    ├── core/
    │   ├── __init__.py
    │   ├── flags.py                       [NEW] PacketFlags IntFlag enum
    │   ├── packet.py                      [NEW] MetadataPacket · DataPacket · AckPacket
    │   ├── integrity.py                   [NEW] CRC32 · SHA256 · streaming SHA256
    │   ├── chunker.py                     [NEW] FileChunker · FileMetadata dataclass
    │   ├── folder_packer.py              [NEW] Folder → ZIP → treat as single file
    │   ├── compressor.py                  [NEW] Compressor (NONE / ZSTD / LZ4)
    │   ├── encryptor.py                   [NEW] Encryptor stub (AES256 future)
    │   ├── adaptive_chunk.py              [NEW] Auto optimal chunk calculator
    │   ├── performance_profiles.py       [NEW] MaxSpeed · Balanced · MaxReliability · Custom
    │   ├── qr_generator.py               [NEW] segno → numpy array
    │   ├── qr_reader.py                  [NEW] OpenCV primary · pyzbar fallback
    │   ├── png_exporter.py               [NEW] Packets → numbered PNG files
    │   ├── png_importer.py               [NEW] PNG folder → reconstructed file
    │   ├── video_generator.py            [NEW] Packets → MP4 / AVI
    │   ├── video_reader.py               [NEW] MP4/AVI → packets (frame cache)
    │   ├── transfer_history.py           [NEW] TransferRecord · HistoryManager
    │   ├── camera_calibrator.py          [NEW] Camera quality checker
    │   ├── benchmarker.py                [NEW] Throughput & decode speed tester
    │   ├── simulator.py                  [NEW] Packet-loss / blur / corruption simulator
    │   └── protocol/
    │       ├── __init__.py
    │       ├── base_protocol.py          [NEW] Abstract TransferProtocol
    │       ├── transport_interface.py    [NEW] Abstract Transport + plugin registry
    │       ├── transfer_session.py       [NEW] Session state · resume JSON persistence
    │       ├── ack_manager.py            [NEW] ACK gen · verify · timeout
    │       ├── retry_manager.py          [NEW] Retry · exponential backoff
    │       └── transports/
    │           ├── __init__.py
    │           ├── live_transport.py     [NEW] LiveQR Transport implementation
    │           ├── secure_transport.py   [NEW] SecureQR Transport implementation
    │           ├── video_transport.py    [NEW] Video Transport implementation
    │           └── png_transport.py      [NEW] PNG folder Transport implementation
    ├── workers/
    │   ├── __init__.py
    │   ├── live_sender_worker.py         [NEW]
    │   ├── live_receiver_worker.py       [NEW]
    │   ├── secure_sender_worker.py       [NEW]
    │   ├── secure_receiver_worker.py     [NEW]
    │   ├── video_gen_worker.py           [NEW]
    │   ├── video_read_worker.py          [NEW]
    │   ├── png_worker.py                 [NEW]
    │   ├── benchmark_worker.py           [NEW]
    │   ├── calibration_worker.py         [NEW]
    │   └── simulator_worker.py           [NEW]
    ├── ui/
    │   ├── __init__.py                    ✅ Done
    │   ├── main_window.py                ✅ Extend (new pages)
    │   ├── navigation.py                 ✅ Extend (new nav items)
    │   ├── theme.py                      ✅ Done
    │   ├── fullscreen_player.py          [NEW]
    │   ├── dialogs/
    │   │   ├── __init__.py
    │   │   ├── metadata_preview.py       [NEW] Metadata confirmation dialog
    │   │   ├── calibration_wizard.py     [NEW] Camera calibration wizard QDialog
    │   │   └── resume_dialog.py          [NEW] Session resume prompt QDialog
    │   ├── widgets/
    │   │   ├── __init__.py
    │   │   ├── stat_card.py              [NEW]
    │   │   ├── progress_card.py          [NEW]
    │   │   ├── qr_display.py            [NEW]
    │   │   └── live_stats_panel.py      [NEW] Live transfer stats overlay
    │   └── pages/
    │       ├── __init__.py               ✅ Done
    │       ├── base_page.py             ✅ Done
    │       ├── home.py                  ✅ Polish
    │       ├── sender.py                [MODIFY] Full sender UI + profiles + live stats
    │       ├── receiver.py              [MODIFY] Full receiver UI + metadata preview
    │       ├── video.py                 [MODIFY] Generator + Reader tabs
    │       ├── studio.py               [NEW] QR Studio
    │       ├── benchmark.py            [NEW] Benchmark page
    │       ├── simulator.py            [NEW] Transfer Simulator page
    │       ├── history.py              [NEW] Transfer History page
    │       ├── settings_page.py        [MODIFY] Full settings + profiles + persistence
    │       ├── logs.py                 [MODIFY] Real-time log viewer
    │       └── about.py                ✅ Done
    └── tests/
        ├── __init__.py
        ├── test_packet.py
        ├── test_integrity.py
        ├── test_chunker.py
        ├── test_folder_packer.py       [NEW]
        ├── test_compressor.py
        ├── test_adaptive_chunk.py
        ├── test_performance_profiles.py [NEW]
        ├── test_qr_generator.py
        ├── test_qr_reader.py
        ├── test_png_exporter.py
        ├── test_png_importer.py
        ├── test_video_generator.py
        ├── test_video_reader.py
        ├── test_transfer_session.py
        ├── test_transfer_history.py    [NEW]
        ├── test_benchmarker.py         [NEW]
        └── test_simulator.py           [NEW]
```

**Total: ~65 files to create or modify**

---

## Detailed Specifications

---

### #11 — Slim Packet Format (Reduced Overhead)

Keeping **full 48-byte header** on `MetadataPacket` (Packet 0) only. Data packets use a **slim 24-byte header**:

#### MetadataPacket header (48 bytes) — Packet 0
| Field | Type | Bytes | Description |
|-------|------|-------|-------------|
| Magic | uint32 | 4 | `0x51525446` ("QRTF") |
| Protocol Version | uint8 | 1 | `0x01` |
| Flags | uint8 | 1 | `METADATA` flag set |
| Mode | uint8 | 1 | `0=Live, 1=Secure, 2=Video` |
| Reserved | uint8×3 | 3 | Future use |
| Transfer ID | bytes | 16 | UUID4 |
| Timestamp | uint64 | 8 | Unix ms |
| Total Packets | uint32 | 4 | Data packets only (excl. Pkt 0) |
| Metadata Length | uint16 | 2 | JSON payload size |
| CRC32 | uint32 | 4 | Over full header+payload |
| **Payload** | bytes | var | JSON FileMetadata |

#### DataPacket header (24 bytes) — Packets 1..N
| Field | Type | Bytes | Description |
|-------|------|-------|-------------|
| Magic | uint32 | 4 | `0x51525446` |
| Flags | uint8 | 1 | `COMPRESSED`, `ENCRYPTED`, etc. |
| Transfer ID | bytes | 16 | Same UUID4 as metadata |
| Packet Number | uint16 | 2 | 1-indexed (max 65535 data packets) |
| Payload Length | uint8 | 1 | Data byte count (≤223 bytes for QR v10/M) |
| CRC32 | uint32 | 4 | Over header+payload |
| **Payload** | bytes | var | Compressed chunk data |

> **Benefit:** 24-byte header vs 48-byte saves ~20+ bytes per data packet, allowing ~8% more payload per QR code.

#### AckPacket (20 bytes fixed)
| Field | Type | Bytes | Description |
|-------|------|-------|-------------|
| Magic | uint32 | 4 | `0x51525446` |
| Flags | uint8 | 1 | `ACK` flag set |
| Transfer ID | bytes | 16 | Same UUID4 |
| Ack Number | uint16 | 2 | Acknowledged packet number |
| CRC32 | uint32 | 4 | Over full struct |
| *(no payload)* | — | — | — |

---

### #1 — Folder Transfer

#### [NEW] `core/folder_packer.py`
```python
class FolderPacker:
    """Transparently ZIP a folder for transfer, unZIP on receipt."""

    def pack(self, folder_path: Path, output_zip: Path) -> Path:
        """ZIP folder_path → output_zip. Returns zip path."""

    def unpack(self, zip_path: Path, output_dir: Path) -> Path:
        """Extract zip → output_dir. Returns output_dir path."""

    def estimate_size(self, folder_path: Path) -> int:
        """Estimate compressed ZIP size without writing."""
```
- Uses Python stdlib `zipfile` (no extra dependency)
- Preserves directory structure inside the ZIP
- Adds `is_folder: bool` and `original_folder_name: str` fields to `FileMetadata`
- On receiver: if `is_folder == True`, auto-extracts ZIP → restores original folder structure
- UI: file picker shows both "Select File" and "Select Folder" buttons

#### Changes to UI Sender page:
- "Select File" button → opens file dialog
- "Select Folder" button → opens folder dialog
- When folder selected: shows estimated ZIP size, compression ratio, file count
- Transfers proceed identically — folder is just treated as a single ZIP file

---

### #2 — Benchmark Page

#### [NEW] `core/benchmarker.py`
```python
@dataclass
class BenchmarkResult:
    chunk_size: int
    qr_version: int
    error_correction: str
    fps: int
    duplicate_frames: int
    compression_method: str
    avg_encode_speed_bps: float     # bytes/sec encoded
    avg_decode_speed_fps: float     # frames decoded/sec
    failed_frames: int
    duplicate_frames_detected: int
    estimated_throughput_bps: float
    recommended: bool               # True if best overall score

class Benchmarker:
    def run(
        self,
        test_data_size: int,
        configs: list[BenchmarkConfig],
        progress_cb: Callable[[int, int], None]
    ) -> list[BenchmarkResult]: ...

    def find_best(self, results: list[BenchmarkResult]) -> BenchmarkResult: ...
```

#### [NEW] `workers/benchmark_worker.py`
QThread wrapper for `Benchmarker`.

#### [NEW] `ui/pages/benchmark.py`
- Config matrix: chunk size × QR version × EC level × FPS × dup frames × compression
- "Run Benchmark" button
- Live progress during benchmark
- Results table (sortable columns)
- Best recommended config highlighted in green
- "Apply Settings" button → pushes best config to `settings.py`
- Export results as CSV

---

### #3 — Camera Calibration Wizard

#### [NEW] `core/camera_calibrator.py`
```python
@dataclass
class CalibrationResult:
    camera_index: int
    available: bool
    focus_score: float          # Laplacian variance — higher = sharper
    brightness_score: float     # Mean pixel luminance
    qr_readable: bool           # Successfully decoded a test QR
    recommended_distance: str   # "too close" | "optimal" | "too far"
    lighting_quality: str       # "dark" | "adequate" | "bright"
    recommendation: str         # Human-readable guidance

class CameraCalibrator:
    def calibrate(self, camera_index: int) -> CalibrationResult: ...
    def capture_test_frame(self, camera_index: int) -> np.ndarray: ...
```

#### [NEW] `workers/calibration_worker.py`
QThread wrapper for `CameraCalibrator`.

#### [NEW] `ui/dialogs/calibration_wizard.py`
Multi-step `QDialog`:
- **Step 1** — Camera selection + availability check
- **Step 2** — Live camera preview, focus/brightness meter (animated bars)
- **Step 3** — QR readability test (displays a test QR, asks user to point camera)
- **Step 4** — Results summary with colour-coded pass/fail per metric
- **Step 5** — Recommendations + "Start Transfer" or "Adjust and Retry" buttons
- Triggered automatically before first Live/Secure mode use (can be skipped)
- Re-accessible from Settings page ("Calibrate Camera" button)

---

### #4 — Metadata Preview Dialog

#### [NEW] `ui/dialogs/metadata_preview.py`
```python
class MetadataPreviewDialog(QDialog):
    """Shown to receiver after reading Packet 0 (MetadataPacket)."""
    accepted_transfer = Signal()
    rejected_transfer = Signal()
```
Displays in a modal card:
| Field | Example |
|-------|---------|
| 📄 Filename | `project_backup.zip` |
| 📁 Type | Folder transfer (ZIP) |
| 📦 File Size | `14.2 MB` |
| 🔐 SHA256 | `a1b2c3…` (truncated + copy button) |
| ⚙️ Compression | `ZSTD` |
| 📡 Transfer Mode | `Live` |
| 🔢 Total Packets | `847` |
| ⏱ Estimated Time | `~2 min 14 sec` |

Buttons: **Accept Transfer** (green) / **Reject Transfer** (red)

---

### #5 — Live Performance Statistics Panel

#### [NEW] `ui/widgets/live_stats_panel.py`
Collapsible stats panel displayed during any active transfer:
```
┌─ Live Statistics ────────────────────────────────┐
│  TX FPS: 28.4    │  RX FPS: 27.1   │  Speed: 4.2 KB/s │
│  QR Version: 10  │  Chunk: 256 B   │  ETA: 1m 42s     │
│  Received: 312   │  Duplic: 48     │  Corrupt: 0      │
│  Missing: 2      │                 │                  │
└──────────────────────────────────────────────────┘
```
- Updated at 2 Hz from worker signals
- Color-coded: green (healthy), amber (warnings), red (errors)
- Embeds into Sender, Receiver, and Simulator pages

---

### #6 — Performance Profiles

#### [NEW] `core/performance_profiles.py`
```python
class ProfileType(Enum):
    MAX_SPEED       = "max_speed"
    BALANCED        = "balanced"
    MAX_RELIABILITY = "max_reliability"
    CUSTOM          = "custom"

@dataclass
class PerformanceProfile:
    name: ProfileType
    chunk_size: int
    qr_version: int
    error_correction: str   # L / M / Q / H
    duplicate_frames: int
    fps: int
    compression: str        # none / zstd / lz4
    description: str

PROFILES: dict[ProfileType, PerformanceProfile] = {
    ProfileType.MAX_SPEED: PerformanceProfile(
        name=ProfileType.MAX_SPEED,
        chunk_size=...,         # auto-calculated for QR v25/L
        qr_version=25,
        error_correction="L",
        duplicate_frames=1,
        fps=60,
        compression="lz4",      # fastest compression
        description="Highest throughput. Suitable for controlled environments."
    ),
    ProfileType.BALANCED: PerformanceProfile(...),        # QR v15/M, zstd, dup=2
    ProfileType.MAX_RELIABILITY: PerformanceProfile(...), # QR v10/H, dup=5, low FPS
    ProfileType.CUSTOM: PerformanceProfile(...),          # user-defined
}
```
- Profile selector added to Sender page (dropdown)
- Settings page shows active profile with "Customize" button
- Selecting a profile auto-fills all related settings
- Manual setting change auto-switches to CUSTOM profile

---

### #7 — Transfer Simulator

#### [NEW] `core/simulator.py`
```python
@dataclass
class SimulatorConfig:
    packet_loss_rate: float     # 0.0–1.0, probability of frame drop
    corruption_rate: float      # 0.0–1.0, probability of bit flip
    duplicate_rate: float       # 0.0–1.0, probability of frame repeated
    motion_blur_sigma: float    # Gaussian blur sigma (0 = none)
    fps_cap: int                # Artificial FPS limit
    camera_delay_ms: int        # Simulated camera decode delay

class TransferSimulator:
    """Simulates a full transfer loop on one machine — no camera needed."""

    def run_live_simulation(
        self,
        file_path: Path,
        config: SimulatorConfig,
        on_progress: Callable,
    ) -> SimulationResult: ...
```
- Sender generates QR images in-process
- Simulator applies degradation (blur, corrupt, drop, duplicate)
- Simulated receiver decodes the degraded frames
- Measures actual throughput, failure rates, and successful recovery

#### [NEW] `workers/simulator_worker.py`
QThread wrapper for `TransferSimulator`.

#### [NEW] `ui/pages/simulator.py`
- Sliders for each degradation parameter
- File picker (test payload)
- "Run Simulation" button
- Live QR preview showing degraded frames
- Live stats panel showing real-time decode metrics
- Final simulation report (success rate, throughput, recommended fixes)

---

### #8 — Plugin Transport Architecture

#### [NEW] `core/protocol/transport_interface.py`
```python
from abc import ABC, abstractmethod

class Transport(ABC):
    """
    Abstract base for all transport backends.
    To add a new transport: subclass Transport, implement 4 methods,
    call TransportRegistry.register(). No other file needs modification.
    """
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def send_frame(self, data: bytes) -> None: ...

    @abstractmethod
    def receive_frame(self) -> bytes | None: ...

    @abstractmethod
    def is_available(self) -> bool: ...


class TransportRegistry:
    """Plugin registry — automatic discovery from transports/ package."""
    _registry: dict[str, type[Transport]] = {}

    @classmethod
    def register(cls, transport_cls: type[Transport]) -> None: ...

    @classmethod
    def get(cls, name: str) -> type[Transport]: ...

    @classmethod
    def list_available(cls) -> list[str]: ...

    @classmethod
    def discover(cls) -> None:
        """Auto-import all modules in core/protocol/transports/ and register."""
```

#### [NEW] `core/protocol/transports/live_transport.py`
```python
@TransportRegistry.register   # decorator auto-registers on import
class LiveQRTransport(Transport):
    name = "live_qr"
    def send_frame(self, data: bytes) -> None: ...   # display QR on screen
    def receive_frame(self) -> bytes | None: ...     # read from camera
    def is_available(self) -> bool: ...              # check camera
```

Similar pattern for `secure_transport.py`, `video_transport.py`, `png_transport.py`.

> **To add Bluetooth later:** Create `bluetooth_transport.py` in `transports/`, implement 4 methods. Done.

---

### #9 — Transfer History

#### [NEW] `core/transfer_history.py`
```python
@dataclass
class TransferRecord:
    transfer_id: str
    filename: str
    filesize: int
    transfer_mode: str
    started_at: float           # Unix timestamp
    finished_at: float
    duration_seconds: float
    sha256: str
    avg_speed_bps: float
    result: str                 # "success" | "failed" | "cancelled"
    output_path: str
    error_message: str | None

class HistoryManager:
    """Persists transfer records as JSON array in output_folder/history.json."""
    def add(self, record: TransferRecord) -> None: ...
    def load_all(self) -> list[TransferRecord]: ...
    def delete(self, transfer_id: str) -> None: ...
    def clear(self) -> None: ...
    def export_csv(self, output_path: Path) -> None: ...
```

#### [NEW] `ui/pages/history.py`
- Table view: Filename · Size · Mode · Date · Duration · Speed · Result
- Click row → show full details in side panel (SHA256, output path, error)
- "Open Folder" button → reveal output folder in Explorer
- "Delete Entry" button
- "Clear All History" button (with confirm dialog)
- "Export CSV" button
- Filter by result (All / Success / Failed / Cancelled)
- Sort by any column

---

### #10 — Documentation

#### [NEW] `docs/` directory with 6 files:

| File | Contents |
|------|----------|
| `Architecture.md` | 4-layer diagram · layer responsibilities · import rules · adding new layers |
| `Protocol.md` | Transfer protocol state machines for all 3 modes · ACK flow · retry flow |
| `PacketFormat.md` | Full binary format tables · MetadataPacket JSON schema · AckPacket format |
| `DeveloperGuide.md` | Installation · running tests · adding a transport · adding a UI page |
| `BenchmarkGuide.md` | How to use Benchmark page · interpreting results · hardware recommendations |
| `Contributing.md` | PR guidelines · code style · test requirements · commit format |

---

## Navigation Update

Navigation bar will have **10 pages** (updated `navigation.py`):

```
🏠 Home  |  📤 Sender  |  📥 Receiver  |  🎬 Video  |  🎨 Studio
📊 Benchmark  |  🔬 Simulator  |  📋 History  |  ⚙️ Settings  |  📝 Logs  |  ℹ️ About
```

Due to width constraints, navigation will be split into two rows or use a collapsible sidebar on smaller windows.

---

## Complete Development Phases

| Phase | Focus | Key Deliverables | Test Gate |
|-------|-------|-----------------|-----------|
| **2** | Core packet system | `flags.py`, `packet.py`, `integrity.py`, `chunker.py`, `folder_packer.py`, `compressor.py`, `encryptor.py`, `adaptive_chunk.py`, `performance_profiles.py`, `protocol/` skeleton | Packet serialize/deserialize round-trip ✓ |
| **3** | QR Engine | `qr_generator.py`, `qr_reader.py` | Encode → decode 100 random payloads ✓ |
| **4** | PNG Export/Import | `png_exporter.py`, `png_importer.py` | Export 50 QRs, import folder, SHA256 match ✓ |
| **5** | Live Transfer | `live_*_worker.py`, full Sender + Receiver pages, `live_stats_panel.py`, `calibration_wizard.py`, `metadata_preview.py` | Live file transfer round-trip ✓ |
| **6** | Folder Transfer | `folder_packer.py` integration, Sender "Select Folder" button | Folder round-trip (ZIP + restore) ✓ |
| **7** | Secure Transfer | `secure_*_worker.py`, `ack_manager.py`, `retry_manager.py` | ACK round-trip, retry on timeout ✓ |
| **8** | Video Generator | `video_generator.py`, `video_gen_worker.py`, Video page (Generator tab) | Generate MP4 and AVI ✓ |
| **9** | Video Reader | `video_reader.py`, `video_read_worker.py`, Video page (Reader tab) | Decode MP4 → SHA256 match ✓ |
| **10** | QR Studio | `studio.py`, `fullscreen_player.py` | Preview, export, play fullscreen ✓ |
| **11** | Benchmark + Simulator | `benchmarker.py`, `simulator.py`, `benchmark_worker.py`, `simulator_worker.py`, Benchmark + Simulator pages | Run benchmark, apply settings ✓ |
| **12** | Transfer History | `transfer_history.py`, `history.py` | Save, list, delete, export CSV ✓ |
| **13** | Settings + Logs + Widgets + Profiles | Full settings persistence, real-time logs, custom widgets, profile system | Settings persist across restarts ✓ |
| **14** | Tests + Docs + Polish | 18 test files (≥80% core coverage), `docs/`, README rewrite, final bug fixes | `pytest --cov=app/core ≥ 80%` ✓ |

---

## New Dependencies

```
zstandard>=0.22.0    # ZSTD compression
lz4>=4.3.3           # LZ4 compression
pytest-cov>=4.1.0    # Coverage reporting
```

Install command:
```bash
C:\Users\HP\Uday\virtual_envirment\Scripts\pip.exe install zstandard lz4 pytest-cov
```

---

## Test Suite (≥80% Core Coverage Target)

| Test File | What It Tests |
|-----------|---------------|
| `test_packet.py` | Slim header, metadata header, ACK format, CRC, flags, serialize/deserialize |
| `test_integrity.py` | CRC32, SHA256, streaming SHA256 on large files |
| `test_chunker.py` | Chunk sizes, metadata JSON round-trip, is_folder field |
| `test_folder_packer.py` | ZIP folder, unpack, directory structure preservation |
| `test_compressor.py` | ZSTD + LZ4 compress/decompress round-trip, ratio estimation |
| `test_adaptive_chunk.py` | Optimal chunk for QR v1-40, all EC levels |
| `test_performance_profiles.py` | All 4 profiles load, chunk sizes within QR capacity |
| `test_qr_generator.py` | Generate from bytes, from packet, size constraints, auto-version |
| `test_qr_reader.py` | OpenCV decode, pyzbar fallback, round-trip 100 payloads |
| `test_png_exporter.py` | File naming, metadata frame, end frame, progress callback |
| `test_png_importer.py` | Sorted reading, duplicate skip, missing detection, SHA256 |
| `test_video_generator.py` | MP4 frame count, AVI generation, duplicate frame count |
| `test_video_reader.py` | Frame cache, corrupt packet skip, missing detection, SHA256 |
| `test_transfer_session.py` | Save, load, resume, delete, find_incomplete |
| `test_transfer_history.py` | Add record, load all, delete, clear, export CSV |
| `test_benchmarker.py` | Run config matrix, find_best result, progress callback |
| `test_simulator.py` | Packet loss sim, corruption sim, blur sim, result validation |
| `test_camera_calibrator.py` | Focus score calculation, brightness scoring (mock camera) |

Run:
```bash
C:\Users\HP\Uday\virtual_envirment\Scripts\python.exe -m pytest app/tests/ -v --cov=app/core --cov-report=term-missing
```

---

## Per-Phase Development Checklist

For **every** phase, strictly follow:

1. Implement the feature completely — no stubs, no TODOs in production code paths
2. Run `python main.py` — verify zero runtime errors
3. Manually exercise the new feature
4. Run the phase's unit tests
5. Fix every discovered bug
6. Refactor if code smells detected
7. Run all previous tests — verify no regressions
8. Only then proceed to the next phase

> The project must be fully functional at every commit.

---

## Final Acceptance Criteria

- [ ] All 18 test files pass with 0 failures
- [ ] `pytest --cov=app/core` reports ≥ 80% coverage
- [ ] Live transfer round-trip: any file → SHA256 verified on receiver ✓
- [ ] Folder transfer round-trip: folder → ZIP → transfer → restore folder structure ✓
- [ ] Secure transfer: stop-and-wait with ACK, retry on timeout ✓
- [ ] Video round-trip: file → MP4 → decode → SHA256 match ✓
- [ ] PNG round-trip: file → PNG folder → import → SHA256 match ✓
- [ ] Benchmark page: runs matrix, identifies best settings ✓
- [ ] Simulator: runs without physical camera, reports accurate stats ✓
- [ ] Camera calibration wizard: completes 5-step flow ✓
- [ ] Metadata preview dialog: shows on receiver before accepting transfer ✓
- [ ] Performance profiles: switching profile updates all related settings ✓
- [ ] Transfer history: persists across app restarts, exportable as CSV ✓
- [ ] Session resume: kill app mid-transfer → reopen → resume prompt → complete ✓
- [ ] All `docs/` files present and complete ✓
- [ ] README covers all 3 transfer modes, installation, protocol spec ✓
