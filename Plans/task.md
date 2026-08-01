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
- [/] `app/core/qr_generator.py`
- [/] `app/core/qr_reader.py`
- [/] Tests: test_qr_generator, test_qr_reader
- [ ] Verify app launches + QR round-trip

## Phase 4 — PNG Export/Import
- [ ] `app/core/png_exporter.py`
- [ ] `app/core/png_importer.py`
- [ ] `app/workers/png_worker.py`
- [ ] Tests: test_png_exporter, test_png_importer
- [ ] Verify export + import round-trip

## Phase 5 — Live Transfer
- [ ] `app/workers/live_sender_worker.py`
- [ ] `app/workers/live_receiver_worker.py`
- [ ] `app/ui/widgets/__init__.py`
- [ ] `app/ui/widgets/stat_card.py`
- [ ] `app/ui/widgets/progress_card.py`
- [ ] `app/ui/widgets/qr_display.py`
- [ ] `app/ui/widgets/live_stats_panel.py`
- [ ] `app/ui/dialogs/__init__.py`
- [ ] `app/ui/dialogs/metadata_preview.py`
- [ ] `app/ui/dialogs/calibration_wizard.py`
- [ ] `app/ui/dialogs/resume_dialog.py`
- [ ] `app/core/camera_calibrator.py`
- [ ] `app/workers/calibration_worker.py`
- [ ] `app/ui/pages/sender.py` (full implementation)
- [ ] `app/ui/pages/receiver.py` (full implementation)
- [ ] Live transfer round-trip test

## Phase 6 — Folder Transfer
- [ ] `folder_packer.py` integration in sender/receiver
- [ ] "Select Folder" UI in sender
- [ ] `tests/test_folder_packer.py`
- [ ] Folder round-trip verified

## Phase 7 — Secure Transfer
- [ ] `app/workers/secure_sender_worker.py`
- [ ] `app/workers/secure_receiver_worker.py`
- [ ] `app/core/protocol/transports/secure_transport.py` (full impl)
- [ ] Secure mode integrated in sender/receiver pages
- [ ] ACK round-trip verified

## Phase 8 — Video Generator
- [ ] `app/core/video_generator.py`
- [ ] `app/workers/video_gen_worker.py`
- [ ] `app/ui/pages/video.py` (generator tab)
- [ ] `tests/test_video_generator.py`
- [ ] MP4 + AVI generation verified

## Phase 9 — Video Reader
- [ ] `app/core/video_reader.py`
- [ ] `app/workers/video_read_worker.py`
- [ ] `app/ui/pages/video.py` (reader tab)
- [ ] `tests/test_video_reader.py`
- [ ] Video decode → SHA256 verified

## Phase 10 — QR Studio
- [ ] `app/ui/pages/studio.py`
- [ ] `app/ui/fullscreen_player.py`
- [ ] Preview + export + fullscreen verified

## Phase 11 — Benchmark + Simulator
- [ ] `app/core/benchmarker.py`
- [ ] `app/core/simulator.py`
- [ ] `app/workers/benchmark_worker.py`
- [ ] `app/workers/simulator_worker.py`
- [ ] `app/ui/pages/benchmark.py`
- [ ] `app/ui/pages/simulator.py`
- [ ] Tests: test_benchmarker, test_simulator

## Phase 12 — Transfer History
- [ ] `app/core/transfer_history.py`
- [ ] `app/ui/pages/history.py`
- [ ] `tests/test_transfer_history.py`

## Phase 13 — Settings + Logs + Widgets Polish
- [ ] `app/ui/pages/settings_page.py` (full impl)
- [ ] `app/ui/pages/logs.py` (full impl)
- [ ] Navigation update (all new pages)
- [ ] `app/ui/main_window.py` (all pages registered)

## Phase 14 — Tests + Docs + Polish
- [ ] All 18 test files passing
- [ ] `pytest --cov=app/core` ≥ 80%
- [ ] `docs/Architecture.md`
- [ ] `docs/Protocol.md`
- [ ] `docs/PacketFormat.md`
- [ ] `docs/DeveloperGuide.md`
- [ ] `docs/BenchmarkGuide.md`
- [ ] `docs/Contributing.md`
- [ ] `README.md` full rewrite
- [ ] `requirements.txt` pinned versions
- [ ] Final acceptance criteria verified
