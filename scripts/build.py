"""Build script for QR Transfer."""

import subprocess
import sys
from pathlib import Path

def main():
    print("Building QR Transfer with PyInstaller...")
    
    root_dir = Path(__file__).parent.parent.absolute()
    
    # We will build a single directory rather than a single file
    # so that the app starts fast and we can easily package it into an installer.
    
    command = [
        sys.executable, "-m", "PyInstaller",
        "--name=QRTransfer",
        "--windowed",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--icon=NONE", # We could add an icon here if we had one
        str(root_dir / "app" / "main.py")
    ]
    
    try:
        subprocess.run(command, check=True, cwd=str(root_dir))
        print("Build complete! Output is in the 'dist/QRTransfer' folder.")
    except subprocess.CalledProcessError as e:
        print(f"Build failed with error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
