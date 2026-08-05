"""Tests for video generator."""

import tempfile
from pathlib import Path
import pytest
import cv2

from app.core.video_generator import VideoGenerator


def test_video_generator_roundtrip():
    with tempfile.TemporaryDirectory() as td:
        temp_dir = Path(td)
        source_file = temp_dir / "source.txt"
        source_file.write_bytes(b"Video generation test! " * 50)
        
        output_video = temp_dir / "output.mp4"
        
        gen = VideoGenerator(fps=10.0, qr_version=None)
        gen.generate(source_file, output_video, chunk_size=100)
        
        assert output_video.exists()
        assert output_video.stat().st_size > 0
        
        # Verify it can be opened and has frames
        cap = cv2.VideoCapture(str(output_video))
        assert cap.isOpened()
        
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        assert frame_count > 0
        
        # 10 fps for 1 second = 10 metadata frames. Data frames = len(data) / 100 ~ 12 frames
        assert frame_count >= 10
        cap.release()
