"""
Folder packing and unpacking for QR Transfer.

Enables transferring an entire directory by transparently compressing it
into a ZIP archive before chunking, and automatically extracting on receipt.

The ``FolderPacker`` uses only Python stdlib ``zipfile`` — no extra
dependencies required.

Workflow (send side):
    folder_path → FolderPacker.pack() → zip_path → FileChunker → packets

Workflow (receive side):
    packets → reconstructed zip_path → FolderPacker.unpack() → output_dir
"""

import zipfile
from pathlib import Path


class FolderPacker:
    """
    ZIP-based folder packer / unpacker for transparent folder transfer.

    All operations are deterministic — the same folder always produces the
    same ZIP structure (files sorted by relative path).

    Example::

        packer = FolderPacker()
        zip_path = packer.pack(Path("my_folder"), Path("my_folder.zip"))
        # ... transfer zip_path ...
        output_dir = packer.unpack(zip_path, Path("received/"))
    """

    # ------------------------------------------------------------------
    def pack(self, folder_path: Path, output_zip: Path) -> Path:
        """
        Compress *folder_path* into *output_zip*.

        The ZIP preserves the full directory structure relative to
        *folder_path*'s parent.  Files are stored in sorted order so that
        the archive is reproducible.

        Args:
            folder_path: Path to the source directory.
            output_zip:  Destination ZIP file path.

        Returns:
            *output_zip* path (for chaining).

        Raises:
            NotADirectoryError: If *folder_path* is not a directory.
            FileExistsError:    If *output_zip* already exists.
        """
        if not folder_path.is_dir():
            raise NotADirectoryError(f"Not a directory: {folder_path}")
        if output_zip.exists():
            raise FileExistsError(f"Output ZIP already exists: {output_zip}")

        output_zip.parent.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for file_path in sorted(folder_path.rglob("*")):
                if file_path.is_file():
                    arcname = file_path.relative_to(folder_path.parent)
                    zf.write(file_path, arcname)

        return output_zip

    # ------------------------------------------------------------------
    def unpack(self, zip_path: Path, output_dir: Path) -> Path:
        """
        Extract *zip_path* into *output_dir*, restoring original structure.

        Args:
            zip_path:   Path to the ZIP archive.
            output_dir: Directory into which files will be extracted.

        Returns:
            *output_dir* (for chaining).

        Raises:
            FileNotFoundError: If *zip_path* does not exist.
            zipfile.BadZipFile: If the archive is corrupt.
        """
        if not zip_path.exists():
            raise FileNotFoundError(f"ZIP not found: {zip_path}")

        output_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(output_dir)

        return output_dir

    # ------------------------------------------------------------------
    def estimate_size(self, folder_path: Path) -> int:
        """
        Estimate the compressed ZIP size without writing anything to disk.

        Creates an in-memory ZIP and measures its size.  Suitable for small
        to medium folders; large folders (> 1 GB) should use a heuristic
        instead.

        Args:
            folder_path: Path to the directory to estimate.

        Returns:
            Estimated compressed size in bytes.

        Raises:
            NotADirectoryError: If *folder_path* is not a directory.
        """
        if not folder_path.is_dir():
            raise NotADirectoryError(f"Not a directory: {folder_path}")

        import io
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for file_path in sorted(folder_path.rglob("*")):
                if file_path.is_file():
                    arcname = file_path.relative_to(folder_path.parent)
                    zf.write(file_path, arcname)
        return buf.tell()

    # ------------------------------------------------------------------
    def count_files(self, folder_path: Path) -> int:
        """
        Return the number of regular files inside *folder_path* (recursive).

        Args:
            folder_path: Path to the directory.

        Returns:
            Total file count.
        """
        return sum(1 for p in folder_path.rglob("*") if p.is_file())
