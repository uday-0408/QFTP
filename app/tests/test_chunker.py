"""Tests for FileChunker and FileMetadata (app/core/chunker.py)."""

import json
import tempfile
from pathlib import Path

import pytest

from app.core.chunker import FileChunker, FileMetadata, _count_chunks


class TestCountChunks:
    def test_exact_multiple(self):
        assert _count_chunks(1000, 100) == 10

    def test_remainder(self):
        assert _count_chunks(1001, 100) == 11

    def test_single_byte(self):
        assert _count_chunks(1, 100) == 1

    def test_zero_size(self):
        assert _count_chunks(0, 100) == 0

    def test_chunk_larger_than_file(self):
        assert _count_chunks(50, 100) == 1


class TestFileChunker:
    def _make_file(self, size: int) -> tuple[Path, bytes]:
        data = bytes(range(256)) * (size // 256 + 1)
        data = data[:size]
        with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as f:
            f.write(data)
            return Path(f.name), data

    def test_chunks_reassemble_correctly(self):
        size = 1023
        path, original = self._make_file(size)
        try:
            chunker = FileChunker(path, chunk_size=100)
            result = b"".join(chunker)
            assert result == original
        finally:
            path.unlink()

    def test_last_chunk_shorter(self):
        path, _ = self._make_file(250)
        try:
            chunker = FileChunker(path, chunk_size=100)
            chunks = list(chunker)
            assert len(chunks) == 3
            assert len(chunks[-1]) == 50  # 250 - 200
        finally:
            path.unlink()

    def test_total_chunks_property(self):
        path, _ = self._make_file(500)
        try:
            assert FileChunker(path, chunk_size=100).total_chunks == 5
            assert FileChunker(path, chunk_size=501).total_chunks == 1
        finally:
            path.unlink()

    def test_len_equals_total_chunks(self):
        path, _ = self._make_file(300)
        try:
            chunker = FileChunker(path, chunk_size=100)
            assert len(chunker) == chunker.total_chunks
        finally:
            path.unlink()

    def test_invalid_chunk_size_raises(self):
        path, _ = self._make_file(100)
        try:
            with pytest.raises(ValueError):
                FileChunker(path, chunk_size=0)
            with pytest.raises(ValueError):
                FileChunker(path, chunk_size=-1)
        finally:
            path.unlink()

    def test_nonexistent_file_raises(self):
        with pytest.raises(FileNotFoundError):
            FileChunker(Path("/nonexistent.bin"), chunk_size=100)

    def test_chunks_generator(self):
        path, original = self._make_file(300)
        try:
            chunker = FileChunker(path, chunk_size=100)
            result = b""
            for idx, chunk in chunker.chunks():
                assert idx >= 0
                result += chunk
            assert result == original
        finally:
            path.unlink()

    def test_iterable_multiple_times(self):
        path, original = self._make_file(200)
        try:
            chunker = FileChunker(path, chunk_size=50)
            first  = b"".join(chunker)
            second = b"".join(chunker)
            assert first == second == original
        finally:
            path.unlink()


class TestFileMetadata:
    def _make_temp_file(self, content: bytes = b"test content") -> Path:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as f:
            f.write(content)
            return Path(f.name)

    def test_from_file_builds_correctly(self):
        content = b"hello world" * 100
        path = self._make_temp_file(content)
        try:
            meta = FileMetadata.from_file(path, chunk_size=100)
            assert meta.filename      == path.name
            assert meta.filesize      == len(content)
            assert meta.chunk_size    == 100
            assert meta.total_packets == _count_chunks(len(content), 100)
            assert len(meta.sha256)   == 64
        finally:
            path.unlink()

    def test_json_round_trip(self):
        path = self._make_temp_file()
        try:
            meta = FileMetadata.from_file(path, chunk_size=256)
            json_str = meta.to_json()
            recovered = FileMetadata.from_json(json_str)
            assert recovered.filename     == meta.filename
            assert recovered.sha256       == meta.sha256
            assert recovered.chunk_size   == meta.chunk_size
            assert recovered.is_folder    == meta.is_folder
        finally:
            path.unlink()

    def test_to_json_is_valid_json(self):
        path = self._make_temp_file()
        try:
            meta = FileMetadata.from_file(path, chunk_size=128)
            parsed = json.loads(meta.to_json())
            assert "filename" in parsed
            assert "sha256" in parsed
        finally:
            path.unlink()

    def test_is_folder_flag(self):
        path = self._make_temp_file()
        try:
            meta = FileMetadata.from_file(
                path, chunk_size=128,
                is_folder=True,
                original_folder_name="my_folder",
            )
            json_str = meta.to_json()
            recovered = FileMetadata.from_json(json_str)
            assert recovered.is_folder            is True
            assert recovered.original_folder_name == "my_folder"
        finally:
            path.unlink()

    def test_extension_captured(self):
        path = self._make_temp_file()
        try:
            meta = FileMetadata.from_file(path, chunk_size=100)
            assert meta.extension == ".txt"
        finally:
            path.unlink()
