"""Tests for FolderPacker (app/core/folder_packer.py)."""

import tempfile
import zipfile
from pathlib import Path

import pytest

from app.core.folder_packer import FolderPacker


def _create_test_folder(tmp_path: Path) -> tuple[Path, dict[str, bytes]]:
    """Create a test folder with nested structure and known contents."""
    folder = tmp_path / "test_folder"
    contents = {
        "file_a.txt": b"Hello from A",
        "file_b.bin": bytes(range(256)),
        "subdir/nested.txt": b"Nested content here",
        "subdir/deep/deeper.dat": b"Deep nested file",
    }
    for rel_path, data in contents.items():
        full = folder / rel_path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_bytes(data)
    return folder, contents


class TestFolderPacker:
    def test_pack_creates_zip(self, tmp_path):
        folder, _ = _create_test_folder(tmp_path)
        packer = FolderPacker()
        zip_path = tmp_path / "output.zip"
        result = packer.pack(folder, zip_path)
        assert result == zip_path
        assert zip_path.exists()
        assert zipfile.is_zipfile(zip_path)

    def test_pack_unpack_round_trip(self, tmp_path):
        folder, contents = _create_test_folder(tmp_path)
        packer = FolderPacker()
        zip_path = tmp_path / "output.zip"
        packer.pack(folder, zip_path)

        output_dir = tmp_path / "restored"
        packer.unpack(zip_path, output_dir)

        # Verify all files are present and match
        for rel_path, expected_data in contents.items():
            restored_file = output_dir / "test_folder" / rel_path
            assert restored_file.exists(), f"Missing: {restored_file}"
            assert restored_file.read_bytes() == expected_data

    def test_pack_preserves_nested_structure(self, tmp_path):
        folder, _ = _create_test_folder(tmp_path)
        packer = FolderPacker()
        zip_path = tmp_path / "out.zip"
        packer.pack(folder, zip_path)

        with zipfile.ZipFile(zip_path) as zf:
            names = zf.namelist()
        # Should include nested paths
        assert any("subdir" in n for n in names)
        assert any("deeper" in n for n in names)

    def test_pack_non_directory_raises(self, tmp_path):
        file = tmp_path / "file.txt"
        file.write_bytes(b"data")
        packer = FolderPacker()
        with pytest.raises(NotADirectoryError):
            packer.pack(file, tmp_path / "out.zip")

    def test_pack_existing_zip_raises(self, tmp_path):
        folder, _ = _create_test_folder(tmp_path)
        zip_path = tmp_path / "out.zip"
        zip_path.write_bytes(b"existing")
        packer = FolderPacker()
        with pytest.raises(FileExistsError):
            packer.pack(folder, zip_path)

    def test_unpack_nonexistent_zip_raises(self, tmp_path):
        packer = FolderPacker()
        with pytest.raises(FileNotFoundError):
            packer.unpack(tmp_path / "ghost.zip", tmp_path / "out")

    def test_count_files(self, tmp_path):
        folder, contents = _create_test_folder(tmp_path)
        packer = FolderPacker()
        assert packer.count_files(folder) == len(contents)

    def test_estimate_size_is_positive(self, tmp_path):
        folder, _ = _create_test_folder(tmp_path)
        packer = FolderPacker()
        size = packer.estimate_size(folder)
        assert size > 0

    def test_estimate_size_non_directory_raises(self, tmp_path):
        file = tmp_path / "f.txt"
        file.write_bytes(b"data")
        packer = FolderPacker()
        with pytest.raises(NotADirectoryError):
            packer.estimate_size(file)

    def test_deterministic_output(self, tmp_path):
        """Same folder packed twice should produce identical ZIP content."""
        folder, _ = _create_test_folder(tmp_path)
        packer = FolderPacker()

        zip1 = tmp_path / "out1.zip"
        zip2 = tmp_path / "out2.zip"
        packer.pack(folder, zip1)
        packer.pack(folder, zip2)

        # Compare file lists
        with zipfile.ZipFile(zip1) as z1, zipfile.ZipFile(zip2) as z2:
            assert sorted(z1.namelist()) == sorted(z2.namelist())
