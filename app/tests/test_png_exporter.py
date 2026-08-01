"""Tests for PNGExporter (app/core/png_exporter.py)."""

import tempfile
from pathlib import Path
from typing import Optional

import pytest

from app.core.chunker import FileMetadata
from app.core.compressor import CompressionMethod
from app.core.png_exporter import PNGExporter, PNGExportError


def _make_dummy_file(tmp_path: Path, size: int) -> Path:
    f = tmp_path / "source.bin"
    # Create exact size
    data = (bytes(range(256)) * (size // 256 + 1))[:size]
    f.write_bytes(data)
    return f


def _make_metadata(file_path: Path) -> FileMetadata:
    return FileMetadata.from_file(file_path, chunk_size=100)


class TestPNGExporter:
    def test_export_creates_pngs(self, tmp_path):
        source = _make_dummy_file(tmp_path, 250)
        output_dir = tmp_path / "export"
        meta = _make_metadata(source)

        exporter = PNGExporter()
        total_written = exporter.export(
            file_path=source,
            output_dir=output_dir,
            metadata=meta,
            chunk_size=100,
        )

        assert total_written == 4  # 1 metadata + 3 data (250/100 -> 3 chunks)
        pngs = list(output_dir.glob("*.png"))
        assert len(pngs) == 4
        names = {p.name for p in pngs}
        assert "qr_0000.png" in names
        assert "qr_0001.png" in names
        assert "qr_0002.png" in names
        assert "qr_0003.png" in names

    def test_export_source_not_found_raises(self, tmp_path):
        exporter = PNGExporter()
        with pytest.raises(PNGExportError):
            exporter.export(
                file_path=tmp_path / "ghost.bin",
                output_dir=tmp_path / "export",
                metadata=FileMetadata("ghost.bin", ".bin", 100, 100, "abc", 50, 2),
                chunk_size=100,
            )

    def test_export_cancellation(self, tmp_path):
        source = _make_dummy_file(tmp_path, 500)
        output_dir = tmp_path / "export"
        meta = _make_metadata(source)

        exporter = PNGExporter()
        
        cancel_calls = 0
        def _cancel():
            nonlocal cancel_calls
            cancel_calls += 1
            return cancel_calls > 2  # Cancel after 2 chunks

        total_written = exporter.export(
            file_path=source,
            output_dir=output_dir,
            metadata=meta,
            chunk_size=100,
            cancelled=_cancel,
        )

        assert total_written == 3  # 1 metadata + 2 data chunks before cancel
        assert len(list(output_dir.glob("*.png"))) == 3

    def test_export_progress_callback(self, tmp_path):
        source = _make_dummy_file(tmp_path, 250)
        output_dir = tmp_path / "export"
        meta = _make_metadata(source)

        exporter = PNGExporter()
        
        progress_events = []
        def _progress(cur, tot):
            progress_events.append((cur, tot))

        exporter.export(
            file_path=source,
            output_dir=output_dir,
            metadata=meta,
            chunk_size=100,
            on_progress=_progress,
        )

        assert progress_events == [
            (0, 4),
            (1, 4),
            (2, 4),
            (3, 4),
        ]

    def test_compression_flag_used(self, tmp_path):
        source = _make_dummy_file(tmp_path, 150)
        output_dir = tmp_path / "export"
        meta = _make_metadata(source)

        exporter = PNGExporter()
        exporter.export(
            file_path=source,
            output_dir=output_dir,
            metadata=meta,
            chunk_size=100,
            compression=CompressionMethod.ZSTD,
        )

        # Output generated successfully with compression
        assert len(list(output_dir.glob("*.png"))) == 3
