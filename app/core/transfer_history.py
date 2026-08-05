"""Transfer history database manager."""

import sqlite3
import contextlib
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime

from app.config import get_config


@dataclass
class TransferRecord:
    """Record of a file transfer."""
    id: Optional[int]
    transfer_id: str
    filename: str
    direction: str  # "send" or "receive"
    mode: str       # "live", "secure", "video"
    status: str     # "success", "failed", "cancelled"
    size_bytes: int
    timestamp: str  # ISO 8601 string
    duration_seconds: float
    error_message: str = ""


class TransferHistoryDB:
    """Manages the SQLite database for transfer history."""
    
    def __init__(self, db_path: Optional[Path] = None):
        if db_path is None:
            config = get_config()
            self.db_path = config.output_folder / "history.db"
        else:
            self.db_path = db_path
            
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        
    def _init_db(self):
        """Create the tables if they don't exist."""
        with contextlib.closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transfers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transfer_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    status TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    duration_seconds REAL NOT NULL,
                    error_message TEXT
                )
            ''')
            conn.commit()
            
    def log_transfer(self, record: TransferRecord) -> int:
        """Insert a new transfer record."""
        with contextlib.closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO transfers (
                    transfer_id, filename, direction, mode, status,
                    size_bytes, timestamp, duration_seconds, error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                record.transfer_id, record.filename, record.direction,
                record.mode, record.status, record.size_bytes,
                record.timestamp, record.duration_seconds, record.error_message
            ))
            conn.commit()
            return cursor.lastrowid
            
    def get_all(self, limit: int = 100, offset: int = 0) -> List[TransferRecord]:
        """Get transfer records ordered by timestamp descending."""
        with contextlib.closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, transfer_id, filename, direction, mode, status,
                       size_bytes, timestamp, duration_seconds, error_message
                FROM transfers
                ORDER BY timestamp DESC
                LIMIT ? OFFSET ?
            ''', (limit, offset))
            
            rows = cursor.fetchall()
            return [
                TransferRecord(
                    id=row[0], transfer_id=row[1], filename=row[2],
                    direction=row[3], mode=row[4], status=row[5],
                    size_bytes=row[6], timestamp=row[7],
                    duration_seconds=row[8], error_message=row[9]
                ) for row in rows
            ]
            
    def clear_history(self) -> None:
        """Delete all records from the database."""
        with contextlib.closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM transfers')
            conn.commit()
