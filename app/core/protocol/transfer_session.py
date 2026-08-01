"""
Transfer session state and resume persistence for QR Transfer.

Every active transfer is persisted to a JSON file in:
    ``<output_folder>/.sessions/<transfer_id>.json``

On unexpected application closure, the session file remains on disk.
At next startup, ``SessionManager.find_incomplete()`` returns any
unfinished sessions so the UI can offer a resume prompt.

Usage::

    manager = SessionManager(sessions_dir=Path.home() / "QRTransfer" / ".sessions")

    # Sender creates a session at start
    session = TransferSession.create(
        transfer_id="…",
        transfer_mode="live",
        metadata=metadata_obj,
        total_packets=200,
        output_file=Path("received_file.png"),
    )
    manager.save(session)

    # Receiver updates as packets arrive
    session.mark_received(5)
    manager.save(session)

    # On completion
    session.status = SessionStatus.COMPLETED
    manager.save(session)
    manager.delete(session.transfer_id)
"""

import json
import time
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional

from app.core.chunker import FileMetadata


class SessionStatus(Enum):
    """Current state of a transfer session."""
    IN_PROGRESS = "in_progress"
    COMPLETED   = "completed"
    FAILED      = "failed"
    CANCELLED   = "cancelled"


@dataclass
class TransferSession:
    """
    Persistent state for one in-progress or completed transfer.

    Attributes:
        transfer_id:      UUID hex string identifying this transfer.
        transfer_mode:    "live", "secure", or "video".
        metadata:         ``FileMetadata`` for the file being transferred.
        total_packets:    Expected number of DataPackets.
        output_file:      Path where the received file will be written.
        received_packets: Set of already-received packet numbers.
        missing_packets:  Packets known to be missing (populated post-scan).
        started_at:       Unix timestamp of transfer start.
        last_updated:     Unix timestamp of last save.
        status:           Current ``SessionStatus``.
        error_message:    Optional error description on failure.
    """

    transfer_id:      str
    transfer_mode:    str
    metadata:         FileMetadata
    total_packets:    int
    output_file:      str                   # stored as str for JSON compat
    received_packets: list[int]             = field(default_factory=list)
    missing_packets:  list[int]             = field(default_factory=list)
    started_at:       float                 = field(default_factory=time.time)
    last_updated:     float                 = field(default_factory=time.time)
    status:           SessionStatus         = SessionStatus.IN_PROGRESS
    error_message:    Optional[str]         = None

    # ------------------------------------------------------------------
    @classmethod
    def create(
        cls,
        transfer_id: str,
        transfer_mode: str,
        metadata: FileMetadata,
        total_packets: int,
        output_file: Path,
    ) -> "TransferSession":
        """
        Factory: create a fresh in-progress session.

        Args:
            transfer_id:   Hex transfer ID string.
            transfer_mode: "live", "secure", or "video".
            metadata:      ``FileMetadata`` for the transferred file.
            total_packets: Expected number of DataPackets.
            output_file:   Where to write the received file.

        Returns:
            A new ``TransferSession`` ready to be saved.
        """
        return cls(
            transfer_id=transfer_id,
            transfer_mode=transfer_mode,
            metadata=metadata,
            total_packets=total_packets,
            output_file=str(output_file),
        )

    # ------------------------------------------------------------------
    def mark_received(self, packet_number: int) -> None:
        """
        Record that *packet_number* has been successfully received.

        Avoids duplicates — safe to call multiple times for the same number.

        Args:
            packet_number: 1-based DataPacket packet_number.
        """
        if packet_number not in self.received_packets:
            self.received_packets.append(packet_number)
        self.last_updated = time.time()

    # ------------------------------------------------------------------
    @property
    def progress(self) -> float:
        """Fraction of packets received (0.0–1.0)."""
        if self.total_packets == 0:
            return 1.0
        return len(self.received_packets) / self.total_packets

    # ------------------------------------------------------------------
    @property
    def is_complete(self) -> bool:
        """True when all expected packets have been received."""
        return len(self.received_packets) >= self.total_packets

    # ------------------------------------------------------------------
    def compute_missing(self) -> list[int]:
        """
        Calculate which packet numbers have not yet been received.

        Returns:
            Sorted list of missing 1-based packet numbers.
        """
        received_set = set(self.received_packets)
        missing = [i for i in range(1, self.total_packets + 1) if i not in received_set]
        self.missing_packets = missing
        return missing

    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        """Serialise to a JSON-compatible dictionary."""
        d = asdict(self)
        d["status"] = self.status.value
        d["metadata"] = asdict(self.metadata)
        return d

    # ------------------------------------------------------------------
    @classmethod
    def from_dict(cls, d: dict) -> "TransferSession":
        """Deserialise from a dictionary (as produced by ``to_dict``)."""
        meta_dict = d.pop("metadata")
        status_str = d.pop("status")
        session = cls(
            transfer_id=d["transfer_id"],
            transfer_mode=d["transfer_mode"],
            metadata=FileMetadata(**meta_dict),
            total_packets=d["total_packets"],
            output_file=d["output_file"],
            received_packets=d.get("received_packets", []),
            missing_packets=d.get("missing_packets", []),
            started_at=d.get("started_at", time.time()),
            last_updated=d.get("last_updated", time.time()),
            status=SessionStatus(status_str),
            error_message=d.get("error_message"),
        )
        return session


# ---------------------------------------------------------------------------
# SessionManager
# ---------------------------------------------------------------------------

class SessionManager:
    """
    Persist and retrieve ``TransferSession`` objects as JSON files.

    Each session is stored as ``<sessions_dir>/<transfer_id>.json``.

    Args:
        sessions_dir: Directory where session files are stored.
    """

    def __init__(self, sessions_dir: Path) -> None:
        """
        Initialise the manager.

        Args:
            sessions_dir: Directory for session files.  Created if absent.
        """
        self.sessions_dir: Path = sessions_dir
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    def save(self, session: TransferSession) -> None:
        """
        Persist *session* to disk (overwrites existing file).

        Args:
            session: Session to persist.
        """
        session.last_updated = time.time()
        path = self._path(session.transfer_id)
        path.write_text(
            json.dumps(session.to_dict(), indent=2),
            encoding="utf-8",
        )

    # ------------------------------------------------------------------
    def load(self, transfer_id: str) -> Optional[TransferSession]:
        """
        Load a session by transfer ID.

        Args:
            transfer_id: The transfer ID to load.

        Returns:
            ``TransferSession`` if found, ``None`` otherwise.
        """
        path = self._path(transfer_id)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return TransferSession.from_dict(data)
        except (json.JSONDecodeError, KeyError, TypeError):
            return None

    # ------------------------------------------------------------------
    def find_incomplete(self) -> list[TransferSession]:
        """
        Return all sessions with status ``IN_PROGRESS``.

        Called at app startup to offer the user a resume prompt.

        Returns:
            List of incomplete ``TransferSession`` objects.
        """
        sessions: list[TransferSession] = []
        for path in sorted(self.sessions_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                session = TransferSession.from_dict(data)
                if session.status == SessionStatus.IN_PROGRESS:
                    sessions.append(session)
            except Exception:
                continue
        return sessions

    # ------------------------------------------------------------------
    def delete(self, transfer_id: str) -> None:
        """
        Delete the session file for *transfer_id*.

        Args:
            transfer_id: Transfer ID whose session file to remove.
        """
        path = self._path(transfer_id)
        if path.exists():
            path.unlink()

    # ------------------------------------------------------------------
    def complete(self, session: TransferSession) -> None:
        """
        Mark *session* as completed, save, then delete the file.

        Args:
            session: The completed session.
        """
        session.status = SessionStatus.COMPLETED
        self.save(session)
        self.delete(session.transfer_id)

    # ------------------------------------------------------------------
    def fail(self, session: TransferSession, error: str) -> None:
        """
        Mark *session* as failed with *error*, then save.

        Args:
            session: The failed session.
            error:   Human-readable error description.
        """
        session.status = SessionStatus.FAILED
        session.error_message = error
        self.save(session)

    # ------------------------------------------------------------------
    def _path(self, transfer_id: str) -> Path:
        """Return the JSON file path for a given transfer ID."""
        return self.sessions_dir / f"{transfer_id}.json"
