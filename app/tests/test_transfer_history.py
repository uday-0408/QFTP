"""Tests for transfer history."""

import tempfile
from pathlib import Path
from datetime import datetime

from app.core.transfer_history import TransferHistoryDB, TransferRecord


def test_transfer_history_crud():
    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "history.db"
        db = TransferHistoryDB(db_path)
        
        record1 = TransferRecord(
            id=None,
            transfer_id="1234",
            filename="test.txt",
            direction="send",
            mode="live",
            status="success",
            size_bytes=1024,
            timestamp=datetime.now().isoformat(),
            duration_seconds=5.0
        )
        
        # Insert
        row_id = db.log_transfer(record1)
        assert row_id is not None
        
        # Fetch
        records = db.get_all()
        assert len(records) == 1
        assert records[0].filename == "test.txt"
        assert records[0].direction == "send"
        
        # Insert second
        record2 = TransferRecord(
            id=None,
            transfer_id="5678",
            filename="test2.txt",
            direction="receive",
            mode="video",
            status="failed",
            size_bytes=2048,
            timestamp=datetime.now().isoformat(),
            duration_seconds=10.0,
            error_message="Oops"
        )
        db.log_transfer(record2)
        
        # Order should be descending timestamp (latest first)
        records = db.get_all()
        assert len(records) == 2
        assert records[0].filename == "test2.txt"
        
        # Clear
        db.clear_history()
        assert len(db.get_all()) == 0
