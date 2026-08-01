"""Tests for PNGImporter (app/core/png_importer.py)."""

import tempfile
from pathlib import Path

import pytest

from app.core.chunker import FileMetadata
from app.core.compressor import CompressionMethod
from app.core.png_exporter import PNGExporter
from app.core.png_importer import PNGImporter, PNGImportError


def _make_dummy_file(tmp_path: Path, size: int) -> Path:
    f = tmp_path / "source.bin"
    # Create exact size
    data = (bytes(range(256)) * (size // 256 + 1))[:size]
    f.write_bytes(data)
    return f


def _make_metadata(file_path: Path) -> FileMetadata:
    return FileMetadata.from_file(file_path, chunk_size=100)


class TestPNGImporter:
    def test_import_round_trip(self, tmp_path):
        source = _make_dummy_file(tmp_path, 250)
        export_dir = tmp_path / "export"
        import_dir = tmp_path / "import"
        meta = _make_metadata(source)

        # 1. Export
        exporter = PNGExporter()
        exporter.export(
            file_path=source,
            output_dir=export_dir,
            metadata=meta,
            chunk_size=100,
            compression=CompressionMethod.NONE,
        )

        # 2. Import
        importer = PNGImporter()
        result = importer.import_folder(
            png_dir=export_dir,
            output_dir=import_dir,
        )

        assert result.success is True
        assert result.sha256_ok is True
        assert not result.missing_packets
        assert result.output_path == import_dir / "source.bin"
        assert result.output_path.read_bytes() == source.read_bytes()

    def test_import_with_compression(self, tmp_path):
        source = _make_dummy_file(tmp_path, 300)
        export_dir = tmp_path / "export"
        import_dir = tmp_path / "import"
        meta = _make_metadata(source)
        meta.compression_method = "zstd"

        exporter = PNGExporter()
        exporter.export(
            file_path=source,
            output_dir=export_dir,
            metadata=meta,
            chunk_size=100,
            compression=CompressionMethod.ZSTD,
        )

        importer = PNGImporter()
        result = importer.import_folder(
            png_dir=export_dir,
            output_dir=import_dir,
        )

        assert result.success is True
        assert result.output_path.read_bytes() == source.read_bytes()

    def test_missing_packet_reported(self, tmp_path):
        source = _make_dummy_file(tmp_path, 250)
        export_dir = tmp_path / "export"
        import_dir = tmp_path / "import"
        meta = _make_metadata(source)

        exporter = PNGExporter()
        exporter.export(
            file_path=source,
            output_dir=export_dir,
            metadata=meta,
            chunk_size=100,
        )

        # Delete packet 2
        (export_dir / "qr_0002.png").unlink()

        importer = PNGImporter()
        result = importer.import_folder(
            png_dir=export_dir,
            output_dir=import_dir,
        )

        assert result.success is False
        assert result.sha256_ok is False
        assert 2 in result.missing_packets

    def test_missing_metadata_raises(self, tmp_path):
        source = _make_dummy_file(tmp_path, 100)
        export_dir = tmp_path / "export"
        import_dir = tmp_path / "import"

        exporter = PNGExporter()
        exporter.export(
            file_path=source,
            output_dir=export_dir,
            metadata=_make_metadata(source),
            chunk_size=100,
        )

        # Delete metadata packet
        (export_dir / "qr_0000.png").unlink()

        importer = PNGImporter()
        with pytest.raises(PNGImportError):
            importer.import_folder(
                png_dir=export_dir,
                output_dir=import_dir,
            )

    def test_empty_folder_raises(self, tmp_path):
        empty_dir = tmp_path / "empty"
        empty_dir.mkdir()
        importer = PNGImporter()
        with pytest.raises(PNGImportError):
            importer.import_folder(empty_dir, tmp_path / "out")

    def test_cancellation(self, tmp_path):
        source = _make_dummy_file(tmp_path, 500)
        export_dir = tmp_path / "export"
        import_dir = tmp_path / "import"

        exporter = PNGExporter()
        exporter.export(
            file_path=source,
            output_dir=export_dir,
            metadata=_make_metadata(source),
            chunk_size=100,
        )

        importer = PNGImporter()
        
        cancel_calls = 0
        def _cancel():
            nonlocal cancel_calls
            cancel_calls += 1
            return cancel_calls > 2  # Cancel after 2 data packets

        result = importer.import_folder(
            png_dir=export_dir,
            output_dir=import_dir,
            cancelled=_cancel,
        )

        assert result.success is False
        # Total data packets = 5, we read 2 before cancel
        assert len(result.missing_packets) == 3 
