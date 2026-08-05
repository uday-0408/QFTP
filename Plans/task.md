# QR Transfer — Build Task List

## Phase 2 — Core Packet System
- [x] Install zstandard, lz4, pytest-cov
- [x] `app/core/flags.py`
- [x] `app/core/integrity.py`
- [x] `app/core/packet.py`
- [x] `app/core/chunker.py`
- [x] `app/core/folder_packer.py`
- [x] `app/core/compressor.py`
- [x] `app/core/encryptor.py`
- [x] `app/core/adaptive_chunk.py`
- [x] `app/core/performance_profiles.py`
- [x] `app/core/protocol/__init__.py`
- [x] `app/core/protocol/transport_interface.py`
- [x] `app/core/protocol/transfer_session.py`
- [x] `app/core/protocol/ack_manager.py`
- [x] `app/core/protocol/retry_manager.py`
- [x] `app/core/protocol/base_protocol.py`
- [x] `app/core/protocol/transports/__init__.py`
- [x] `app/core/protocol/transports/live_transport.py`
- [x] `app/core/protocol/transports/secure_transport.py`
- [x] `app/core/protocol/transports/video_transport.py`
- [x] `app/core/protocol/transports/png_transport.py`
- [x] `app/core/__init__.py` (update exports)
- [x] `app/config/settings.py` (extend with new fields)
- [x] Phase 2 tests: test_packet, test_integrity, test_chunker, test_compressor, test_adaptive_chunk, test_performance_profiles, test_folder_packer, test_transfer_session
- [x] System health check — all systems nominal
- [x] Run pytest — **155 passed, 0 failed, 77% core coverage** ✓

## Phase 3 — QR Engine
- [x] `app/core/qr_generator.py`
- [x] `app/core/qr_reader.py`
- [x] Tests: test_qr_generator, test_qr_reader
- [x] Verify app launches + QR round-trip

## Phase 4 — PNG Export/Import
- [x] `app/core/png_exporter.py`
- [x] `app/core/png_importer.py`
- [x] `app/workers/png_worker.py`
- [x] Tests: test_png_exporter, test_png_importer
- [x] Verify export + import round-trip

## Phase 5 — Live Transfer
- [x] `app/workers/live_sender_worker.py`
- [x] `app/workers/live_receiver_worker.py`
- [x] `app/ui/widgets/__init__.py`
- [x] `app/ui/widgets/stat_card.py`
- [x] `app/ui/widgets/progress_card.py`
- [x] `app/ui/widgets/qr_display.py`
- [x] `app/ui/widgets/live_stats_panel.py`
- [x] `app/ui/dialogs/__init__.py`
- [x] `app/ui/dialogs/metadata_preview.py`
- [x] `app/ui/dialogs/calibration_wizard.py`
- [x] `app/ui/dialogs/resume_dialog.py`
- [x] `app/core/camera_calibrator.py`
- [x] `app/workers/calibration_worker.py`
- [x] `app/ui/pages/sender.py` (full implementation)
- [x] `app/ui/pages/receiver.py` (full implementation)
- [x] Live transfer round-trip test

## Phase 6 — Folder Transfer
- [x] `folder_packer.py` integration in sender/receiver
- [x] UI support for Folder Selection sender
- [x] `tests/test_folder_packer.py`
- [x] Folder round-trip verified

## Phase 7 — Secure Transfer
- [x] `app/workers/secure_sender_worker.py`
- [x] `app/workers/secure_receiver_worker.py`
- [x] `app/core/protocol/transports/secure_transport.py` (full impl)
- [x] Secure mode integrated in sender/receiver pages
- [x] ACK round-trip verified

## Phase 8 — Video Generator
- [x] `app/core/video_generator.py`
- [x] `app/workers/video_gen_worker.py`
- [x] `app/ui/pages/video.py` (generator tab)
- [x] `tests/test_video_generator.py`
- [x] MP4 + AVI generation verified

## Phase 9 — Video Reader
- [x] `app/core/video_reader.py`
- [x] `app/workers/video_read_worker.py`
- [x] `app/ui/pages/video.py` (reader tab)
- [x] `tests/test_video_reader.py`
- [x] Video decode → SHA256 verified

## Phase 10 — QR Studio
- [x] `app/ui/pages/studio.py`
- [x] `app/ui/fullscreen_player.py`
- [x] Preview + export + fullscreen verified

## Phase 11 — Benchmark + Simulator
- [x] `app/core/benchmarker.py`
- [x] `app/core/simulator.py`
- [x] `app/workers/benchmark_worker.py`
- [x] `app/workers/simulator_worker.py`
- [x] `app/ui/pages/benchmark.py`
- [x] `app/ui/pages/simulator.py`
- [x] Tests: test_benchmarker, test_simulator

## Phase 12 — Transfer History
- [x] `app/core/transfer_history.py`
- [x] `app/ui/pages/logs.py` (updated for transfer history)
- [x] Worker integration
- [x] `tests/test_transfer_history.py`

## Phase 13 — Settings + Logs + Widgets Polish
- [x] `app/ui/pages/settings_page.py` (full impl)
- [x] `app/ui/pages/logs.py` (full impl)
- [x] Navigation update (all new pages)
- [x] `app/ui/main_window.py` (all pages registered)

## Phase 14 — Tests + Docs + Polish
- [x] All 18 test files passing
- [x] `pytest --cov=app/core` ≥ 80%
- [x] `docs/Architecture.md`
- [x] `docs/Protocol.md`
- [x] `docs/PacketFormat.md`
- [x] `docs/DeveloperGuide.md`
- [x] `docs/BenchmarkGuide.md`
- [x] `docs/Contributing.md`
- [x] `README.md` full rewrite
- [x] `requirements.txt` pinned versions
- [x] Final acceptance criteria verified
