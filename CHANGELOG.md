# Changelog

All notable changes to Aura Player are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Version numbers follow [Semantic Versioning](https://semver.org/).

---

## [Unreleased]

### Added
- Initial project scaffold with uv, PySide6/QML, python-mpv
- `MpvObject` (QQuickFramebufferObject) — libmpv OpenGL rendering in Qt Quick scene
- `FramelessWindow` with OS-native transparency (Mica / Vibrancy / dark fallback)
- `AmbilightWorker` — real-time video colour extraction via OpenCV K-Means
- `LyricsModel` — `.lrc` parser + QAbstractListModel
- `CrossfadeEngine` — BPM-aware intelligent crossfade via aubio
- `WhisperService` — local AI subtitle transcription (faster-whisper tiny INT8)
- `VoiceDenoiser` — Dialogue Clair mode (mpv lavfi EQ + ONNX upgrade path)
- `AutoFramerate` — xrandr / Win32 / Quartz refresh-rate adjustment
- Full QML UI: `ControlsHUD`, `AmbilightGlow`, `LyricsView`, `ElasticSlider`, `PlayPauseButton`
- GitHub Actions CI (ruff + pytest) and Release (PyInstaller multi-OS) workflows
- Unit tests for lyrics parser, ambilight extractor, crossfade calculator
- Integration test for WhisperService with mocked model
