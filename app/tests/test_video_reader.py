"""Tests for video reader."""

import tempfile
from pathlib import Path
import pytest

from app.core.video_generator import VideoGenerator
from app.core.video_reader import VideoReader


def test_video_reader_roundtrip():
    with tempfile.TemporaryDirectory() as td:
        temp_dir = Path(td)
        source_file = temp_dir / "source.txt"
        source_data = b"Video generation and reading test! " * 50
        source_file.write_bytes(source_data)
        
        output_video = temp_dir / "output.mp4"
        
        # 1. Generate
        gen = VideoGenerator(fps=10.0, qr_version=None)
        gen.generate(source_file, output_video, chunk_size=100)
        
        assert output_video.exists()
        
        # 2. Read
        reader = VideoReader()
        
        def on_metadata(meta):
            return True
            
        output_path = reader.read(
            video_path=output_video,
            output_dir=temp_dir,
            on_metadata=on_metadata
        )
        
        assert output_path.exists()
        assert output_path.read_bytes() == source_data
