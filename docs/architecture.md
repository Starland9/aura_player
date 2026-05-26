# Architecture — Aura Player

## Layer diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        QML / Qt Quick                        │
│  main.qml  ControlsHUD  AmbilightGlow  LyricsView  ...      │
└────────────────────────┬────────────────────────────────────┘
                         │ Q_PROPERTY / Signal / Slot
┌────────────────────────▼────────────────────────────────────┐
│                   Python / PySide6 layer                     │
│  MpvObject   FramelessWindow   LyricsModel   WhisperService  │
│  AmbilightWorker   VoiceDenoiser   CrossfadeEngine           │
└────────────────────────┬────────────────────────────────────┘
                         │ C-Types / ctypes / subprocess
┌────────────────────────▼────────────────────────────────────┐
│                     Native libraries                         │
│     libmpv      OpenCV      aubio      onnxruntime           │
└─────────────────────────────────────────────────────────────┘
```

## Threading model

| Thread | Responsibility |
|---|---|
| **Main (Qt)** | UI rendering, QML engine, user input |
| **AmbilightWorker** | OpenCV K-Means colour extraction from video frames |
| **WhisperWorker** | faster-whisper model inference |
| **mpv internal** | Audio/video decoding & rendering (managed by libmpv) |

All cross-thread communication uses Qt **signals and slots** only.
Direct QObject calls across threads are forbidden.

## Key design decisions

### MpvObject via QQuickFramebufferObject
The only reliable way to render libmpv video inside a QML scene without a
separate X11 window is to share an OpenGL FBO. mpv writes into the FBO via
`MpvRenderContext`; Qt Quick uses it as a texture for the `MpvObject` item.

### QML-first, no Widgets
Widgets cannot achieve 60 FPS GPU-accelerated animations. All UI is in QML.
Python code only exposes data models and slots — zero layout logic in Python.

### AI on demand
`faster-whisper` and `onnxruntime` models are **never** loaded at startup.
They activate only when the user explicitly requests transcription or
Dialogue Clair mode. This keeps cold-start time and RAM usage minimal.

### Platform transparency fallback chain
```
Windows 11 build ≥ 22621 → Mica
Windows older              → Acrylic attempt → dark fallback
macOS                      → Vibrancy → dark fallback
Linux (X11/Wayland)        → Qt WA_TranslucentBackground + dark radial gradient
```
