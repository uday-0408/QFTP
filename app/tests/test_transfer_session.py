"""Tests for TransferSession and SessionManager (app/core/protocol/transfer_session.py)."""

import tempfile
import time
from pathlib import Path

import pytest

from app.core.chunker import FileMetadata
from app.core.protocol.transfer_session import (
    SessionManager,
    SessionStatus,
    TransferSession,
)


def _make_metadata() -> FileMetadata:
    return FileMetadata(
        filename="test.png",
        extension=".png",
        filesize=10240,
        original_filesize=10240,
        sha256="a" * 64,
        chunk_size=256,
        total_packets=40,
    )


def _make_session(output_file: Path | None = None) -> TransferSession:
    return TransferSession.create(
        transfer_id="abc123",
        transfer_mode="live",
        metadata=_make_metadata(),
        total_packets=40,
        output_file=output_file or Path("/tmp/received.png"),
    )


class TestTransferSession:
    def test_create_sets_defaults(self):
        s = _make_session()
        assert s.status          == SessionStatus.IN_PROGRESS
        assert s.received_packets == []
        assert s.missing_packets  == []
        assert s.error_message   is None

    def test_mark_received_adds_packet(self):
        s = _make_session()
        s.mark_received(1)
        s.mark_received(3)
        assert 1 in s.received_packets
        assert 3 in s.received_packets

    def test_mark_received_no_duplicates(self):
        s = _make_session()
        s.mark_received(5)
        s.mark_received(5)
        assert s.received_packets.count(5) == 1

    def test_progress_zero_at_start(self):
        s = _make_session()
        assert s.progress == 0.0

    def test_progress_full_when_complete(self):
        s = _make_session()
        for i in range(1, 41):
            s.mark_received(i)
        assert s.progress == 1.0

    def test_is_complete(self):
        s = _make_session()
        for i in range(1, 41):
            s.mark_received(i)
        assert s.is_complete is True

    def test_not_complete_when_partial(self):
        s = _make_session()
        s.mark_received(1)
        assert s.is_complete is False

    def test_compute_missing(self):
        s = _make_session()
        for i in range(1, 41):
            s.mark_received(i)
        s.received_packets.remove(5)
        s.received_packets.remove(20)
        missing = s.compute_missing()
        assert 5 in missing
        assert 20 in missing
        assert len(missing) == 2

    def test_to_dict_and_from_dict(self):
        s = _make_session()
        s.mark_received(1)
        s.mark_received(2)
        d = s.to_dict()
        recovered = TransferSession.from_dict(d)
        assert recovered.transfer_id     == s.transfer_id
        assert recovered.total_packets   == s.total_packets
        assert recovered.received_packets == s.received_packets
        assert recovered.status          == s.status

    def test_metadata_preserved_in_dict(self):
        s = _make_session()
        d = s.to_dict()
        recovered = TransferSession.from_dict(d)
        assert recovered.metadata.filename == "test.png"
        assert recovered.metadata.sha256   == "a" * 64


class TestSessionManager:
    def test_save_and_load(self, tmp_path):
        manager = SessionManager(tmp_path)
        session = _make_session(tmp_path / "out.png")
        session.transfer_id = "tid001"
        manager.save(session)

        loaded = manager.load("tid001")
        assert loaded is not None
        assert loaded.transfer_id == "tid001"

    def test_load_nonexistent_returns_none(self, tmp_path):
        manager = SessionManager(tmp_path)
        assert manager.load("nonexistent") is None

    def test_delete_removes_file(self, tmp_path):
        manager = SessionManager(tmp_path)
        session = _make_session()
        session.transfer_id = "to_delete"
        manager.save(session)
        manager.delete("to_delete")
        assert manager.load("to_delete") is None

    def test_find_incomplete_returns_in_progress(self, tmp_path):
        manager = SessionManager(tmp_path)

        s1 = _make_session()
        s1.transfer_id = "sess1"
        manager.save(s1)

        s2 = _make_session()
        s2.transfer_id = "sess2"
        s2.status = SessionStatus.COMPLETED
        manager.save(s2)

        incomplete = manager.find_incomplete()
        ids = [s.transfer_id for s in incomplete]
        assert "sess1" in ids
        assert "sess2" not in ids

    def test_complete_deletes_file(self, tmp_path):
        manager = SessionManager(tmp_path)
        session = _make_session()
        session.transfer_id = "complete_me"
        manager.save(session)
        manager.complete(session)
        assert manager.load("complete_me") is None

    def test_fail_saves_error(self, tmp_path):
        manager = SessionManager(tmp_path)
        session = _make_session()
        session.transfer_id = "fail_me"
        manager.save(session)
        manager.fail(session, "Camera disconnected")

        loaded = manager.load("fail_me")
        assert loaded.status        == SessionStatus.FAILED
        assert loaded.error_message == "Camera disconnected"

    def test_last_updated_changes_on_save(self, tmp_path):
        manager = SessionManager(tmp_path)
        session = _make_session()
        session.transfer_id = "ts_test"
        t0 = session.last_updated
        time.sleep(0.05)
        manager.save(session)
        assert session.last_updated > t0
