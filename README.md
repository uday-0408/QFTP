# QR Transfer - File Transfer via QR Codes

A production-quality desktop application for transferring any type of file using QR codes with three different transfer modes.

## Features

- **Live Transfer**: Display QR codes continuously for instant file transfer
- **Secure Transfer**: Stop-and-Wait protocol with ACK verification for guaranteed delivery
- **Video Transfer**: Generate MP4/AVI videos containing QR codes for easy sharing
- **Modern UI**: Professional dark theme with responsive design
- **Full Configuration**: Customize transfer modes, QR settings, video parameters, and more
- **Comprehensive Logging**: Production-quality logging system
- **File Integrity**: CRC32 for packets, SHA256 for complete files

## Architecture

- **SOLID Principles**: Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion
- **Modular Design**: Separated UI, Core Logic, Configuration, and Workers
- **Type Hints**: Full type annotation throughout the codebase
- **No Circular Imports**: Clean dependency management
- **Production Quality**: Professional code structure suitable for open-source release

## Project Structure

```
qr-transfer/
├── app/
│   ├── ui/              # User interface components
│   │   ├── pages/       # Application pages
│   │   ├── theme.py     # Theme and styling
│   │   ├── main_window.py
│   │   └── navigation.py
│   ├── core/            # Business logic (Phase 2+)
│   ├── config/          # Configuration management
│   ├── workers/         # Background workers
│   ├── assets/          # Images, icons, etc.
│   ├── tests/           # Unit tests
│   └── logger.py        # Logging system
├── main.py              # Application entry point
├── requirements.txt     # Python dependencies
└── README.md
```

## Installation

1. Use the specified Python interpreter (DO NOT create a new environment):
   ```
   C:\Users\HP\Uday\virtual_envirment\Scripts\python.exe
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

```bash
python main.py
```

## Technology Stack

- **Backend**: Python 3.12+
- **UI Framework**: PySide6 (Qt for Python)
- **Libraries**: OpenCV, Segno, pyzbar, NumPy, Pillow, Loguru
- **Protocols**: Custom QR packet protocol with CRC32 and SHA256

## Development Phases

### Phase 1: Project Setup ✓
- Project structure
- Configuration system
- Logging system
- Theme system
- Main window and navigation
- All 7 pages

### Phase 2: Packet System
- Packet structure with magic number, protocol version, transfer ID, etc.
- CRC32 for packet verification
- SHA256 for file verification
- File chunking
- Serialization

### Phase 3: QR Code System
- QR generation using Segno
- QR reading using pyzbar
- QR preview in UI

### Phase 4: Live Transfer Mode
- Sender: Generate and display QR codes continuously
- Receiver: Scan and reconstruct file
- No acknowledgements, maximum speed

### Phase 5: Secure Transfer Mode
- Stop-and-Wait protocol
- ACK QR generation
- Automatic retry and resend
- Timeout handling

### Phase 6: Video Generator
- MP4 and AVI generation
- Customizable FPS and resolution
- Metadata and end frames
- Progress tracking

### Phase 7: Video Reader
- Video decoding
- Frame extraction
- QR detection in video
- File reconstruction

### Phase 8: QR Studio
- QR sequence preview
- Image export
- PNG sequence export
- Video generation
- Fullscreen display

### Phase 9: Optimization
- Performance optimization
- Memory management
- Bug fixes
- Code refactoring

### Phase 10: Documentation & Release
- Complete documentation
- README finalization
- requirements.txt verification
- Final testing

## Testing Strategy

Each phase follows a strict testing protocol:
1. Implement feature completely
2. Run the application
3. Test the feature thoroughly
4. Verify no runtime errors
5. Fix all bugs found
6. Refactor if necessary
7. Verify functionality again
8. Move to next phase

**The project always remains in a working state.**

## Code Quality Standards

- Type hints on all public functions
- Dataclasses for configuration
- Enums for constants
- Small, focused functions
- Meaningful variable names
- Comprehensive docstrings
- No placeholder code
- Production-quality implementations

## Logging System

The application uses `loguru` for professional logging:
- Console output with color formatting
- File logging with rotation
- Configurable log levels
- All major events logged

## Configuration

All settings are centralized in `app/config/settings.py` with options for:
- Transfer mode selection
- Chunk size
- QR version and error correction
- Video FPS and resolution
- Camera selection
- Theme selection
- Retry counts and timeouts
- Output folder
- Log level

## License

© 2024 QR Transfer. All rights reserved.

---

**Status**: Phase 1 Complete - Ready for Phase 2 (Packet System)
