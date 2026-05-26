# Aura Player

> Premium open source media player — immersive, AI-powered, GPU-accelerated.

[![CI](https://github.com/landryr/aura-player/actions/workflows/ci.yml/badge.svg)](https://github.com/landryr/aura-player/actions/workflows/ci.yml)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://python.org)

Aura Player is a hybrid Audio/Video player that breaks the mould of traditional media software.
Inspired by the immersive design of Apple Music and the power of Plex, it is designed to feel
like a premium digital object — fluid, intelligent, and visually spectacular.

---

## Features

| Category | Feature |
|---|---|
| **Playback** | 4K HDR, Dolby Vision, AV1, HEVC, FLAC, DSD via libmpv |
| **Visual** | Frameless window with OS-native transparency (Mica / Vibrancy) |
| **Ambilight** | Real-time dynamic background glow from video colours |
| **UI** | 60 FPS GPU-accelerated Qt Quick with elastic controls |
| **Lyrics** | Apple Music-style `.lrc` display with blur & scroll animations |
| **Crossfade** | BPM-aware intelligent audio crossfade between tracks |
| **AI Subtitles** | One-click local AI transcription via Faster-Whisper (no internet) |
| **Dialogue Clair** | Voice isolation equalizer for clearer speech in action movies |
| **Auto-Framerate** | Adjusts monitor Hz to match video FPS (eliminates judder) |

---

## Requirements

### System dependencies

```bash
# Ubuntu / Debian
sudo apt install libmpv-dev ffmpeg

# Fedora
sudo dnf install mpv-libs ffmpeg

# macOS
brew install mpv

# Windows: download libmpv DLL from https://mpv.io/installation/
```

### Python

Python 3.11+ and [uv](https://docs.astral.sh/uv/) are required.

---

## Installation

```bash
git clone https://github.com/landryr/aura-player.git
cd aura-player

# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

uv sync
uv run aura-player
```

---

## Development

```bash
uv sync

# Lint
uv run ruff check src/ tests/

# Format
uv run ruff format src/ tests/

# Tests
uv run pytest tests/unit/ -v
```

---

## Architecture

```
src/aura_player/
├── main.py              # Entry point
├── core/
│   ├── player.py        # MpvObject — libmpv ↔ Qt Quick OpenGL bridge
│   ├── ambilight.py     # QThread colour extractor (OpenCV K-Means)
│   ├── crossfade.py     # BPM-aware crossfade (aubio)
│   ├── lyrics.py        # .lrc parser + QAbstractListModel
│   └── framerate.py     # Auto refresh-rate (xrandr / Win32 / Quartz)
├── ui/
│   ├── app_window.py    # Frameless window manager
│   ├── platform.py      # OS transparency effects
│   └── qml/             # Qt Quick UI (60 FPS GPU-accelerated)
└── ai/
    ├── whisper_service.py  # Faster-Whisper subtitle generation
    └── voice_denoiser.py   # Dialogue Clair audio filter
```

---

## Contributing

See [docs/contributing.md](docs/contributing.md). PRs are welcome!

---

## License

GNU General Public License v3.0 or later. See [LICENSE](LICENSE).
