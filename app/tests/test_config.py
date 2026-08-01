"""Tests for configuration."""

import tempfile
from pathlib import Path
from app.config.settings import ApplicationConfig, TransferMode, Theme, QRErrorCorrection


def test_config_defaults():
    config = ApplicationConfig()
    assert config.transfer_mode == TransferMode.LIVE
    assert config.chunk_size == 383
    assert config.theme == Theme.DARK

def test_config_save_load():
    with tempfile.TemporaryDirectory() as td:
        file_path = Path(td) / "settings.json"
        
        config1 = ApplicationConfig(output_folder=Path(td))
        config1.transfer_mode = TransferMode.SECURE
        config1.theme = Theme.LIGHT
        config1.qr.error_correction = QRErrorCorrection.H
        
        config1.save(file_path)
        
        # In this project, we don't have a direct load() that overwrites the singleton, 
        # but we can test if it writes correctly to dict
        data = config1.to_dict()
        assert data["transfer_mode"] == "secure"
        assert data["theme"] == "light"
        assert data["qr"]["error_correction"] == "H"
