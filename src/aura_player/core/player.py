"""MPV media engine integrated into a Qt Quick (QML) scene via QQuickFramebufferObject.

This is the core of Aura Player's video/audio playback. The MpvObject bridges
libmpv's OpenGL rendering with Qt's scenegraph so that mpv renders directly into
a QML item — no separate window, no XEmbed tricks.

Architecture:
  MpvObject (QQuickFramebufferObject) ←→ MpvRenderer (QQuickFramebufferObject.Renderer)
       │                                          │
       │  signals/slots (thread-safe)             │  called on render thread
       ▼                                          ▼
   mpv.MPV instance                        mpv OpenGL callback

References:
  https://mpv.io/manual/master/#embedding-into-other-programs-libmpv
  https://doc.qt.io/qt-6/qquickframebufferobject.html
"""

from __future__ import annotations

import ctypes
from typing import Any

import mpv
from PySide6.QtCore import (
    Property,
    QObject,
    Qt,
    QTimer,
    Signal,
    Slot,
)
from PySide6.QtGui import QOpenGLContext
from PySide6.QtQml import QmlElement, qmlRegisterType
from PySide6.QtQuick import QQuickFramebufferObject

QML_IMPORT_NAME = "AuraPlayer.Core"
QML_IMPORT_MAJOR_VERSION = 1

# ── Pre-create the mpv instance at import time, BEFORE QGuiApplication is created.
# libmpv must be initialized before Qt claims the X11/OpenGL display or it will crash.
# Ensure C locale for mpv (libmpv checks LC_NUMERIC == "C" at init time).
ctypes.CDLL(None).setlocale(1, b"C")  # LC_NUMERIC = 1
_shared_mpv: mpv.MPV = mpv.MPV(
    vo="libmpv",
    hwdec="auto-safe",  # hardware decoding when available, safe fallback
    keep_open=True,  # do not close after EOF
    loop_playlist="no",
)


@QmlElement
class MpvObject(QQuickFramebufferObject):
    """Qt Quick item that renders a libmpv video stream via OpenGL FBO."""

    # ── Signals ──────────────────────────────────────────────────────────────
    durationChanged = Signal(float)
    positionChanged = Signal(float)
    volumeChanged = Signal(int)
    pausedChanged = Signal(bool)
    mediaLoaded = Signal(str)  # emitted when a new file is opened
    endOfFile = Signal()  # emitted when playback ends naturally
    frameReady = Signal(object)  # emitted with QImage for Ambilight analysis
    _renderRequest = Signal()    # cross-thread bridge: mpv thread → GUI update()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.setMirrorVertically(True)  # libmpv renders upside-down relative to Qt
        # Connect the cross-thread render-request signal to update() on the GUI thread.
        # mpv calls update_cb from its own thread; QueuedConnection posts to the event loop.
        self._renderRequest.connect(self.update, Qt.ConnectionType.QueuedConnection)

        # Reuse the module-level mpv instance (created before QGuiApplication).
        self._mpv = _shared_mpv

        # Observe mpv properties → emit Qt signals
        @self._mpv.property_observer("time-pos")
        def _on_time_pos(name: str, value: float | None) -> None:  # noqa: ARG001
            if value is not None:
                self.positionChanged.emit(value)

        @self._mpv.property_observer("duration")
        def _on_duration(name: str, value: float | None) -> None:  # noqa: ARG001
            if value is not None:
                self.durationChanged.emit(value)

        @self._mpv.property_observer("pause")
        def _on_pause(name: str, value: bool | None) -> None:  # noqa: ARG001
            if value is not None:
                self.pausedChanged.emit(value)

        @self._mpv.property_observer("volume")
        def _on_volume(name: str, value: int | None) -> None:  # noqa: ARG001
            if value is not None:
                self.volumeChanged.emit(value)

        @self._mpv.event_callback("end-file")
        def _on_end_file(*_args: Any) -> None:
            self.endOfFile.emit()

        # Timer for periodic frame capture (Ambilight)
        self._frame_timer = QTimer(self)
        self._frame_timer.setInterval(100)  # 10 FPS capture rate
        self._frame_timer.timeout.connect(self._capture_frame)

    # ── Class method for QML registration ────────────────────────────────────
    @classmethod
    def register_qml_type(cls) -> None:
        """Register MpvObject as a QML type: import AuraPlayer.Core 1.0."""
        qmlRegisterType(cls, "AuraPlayer.Core", 1, 0, "MpvObject")

    # ── QQuickFramebufferObject overrides ─────────────────────────────────────
    def createRenderer(self) -> MpvRenderer:  # type: ignore[override]
        return MpvRenderer(self._mpv, self)

    # ── Public slots (callable from QML) ─────────────────────────────────────
    @Slot(str)
    def load(self, path: str) -> None:
        """Load and play a local media file or URL."""
        self._mpv.play(path)
        self.mediaLoaded.emit(path)
        self._frame_timer.start()
        self.update()

    @Slot()
    def play(self) -> None:
        self._mpv.pause = False

    @Slot()
    def pause(self) -> None:
        self._mpv.pause = True

    @Slot()
    def togglePlayPause(self) -> None:
        self._mpv.command("cycle", "pause")

    @Slot(float)
    def seek(self, position: float) -> None:
        """Seek to an absolute position in seconds."""
        self._mpv.seek(position, "absolute")

    @Slot(float)
    def seekRelative(self, delta: float) -> None:
        """Seek forward/backward by delta seconds."""
        self._mpv.seek(delta, "relative")

    @Slot(str)
    def addSubtitle(self, path: str) -> None:
        """Load an external subtitle file (e.g., .srt generated by Whisper)."""
        self._mpv.command("sub-add", path, "select")

    @Slot(str)
    def setAudioFilter(self, af_string: str) -> None:
        """Apply an mpv audio filter chain string (e.g., for Dialogue Clair)."""
        self._mpv.command("af", "set", af_string)

    @Slot()
    def clearAudioFilter(self) -> None:
        self._mpv.command("af", "clr", "")

    # ── Q_PROPERTY bindings ───────────────────────────────────────────────────
    def _get_position(self) -> float:
        return self._mpv.time_pos or 0.0

    def _set_position(self, value: float) -> None:
        self.seek(value)

    position = Property(float, _get_position, _set_position, notify=positionChanged)

    def _get_duration(self) -> float:
        return self._mpv.duration or 0.0

    duration = Property(float, _get_duration, notify=durationChanged)

    def _get_volume(self) -> int:
        return int(self._mpv.volume or 100)

    def _set_volume(self, value: int) -> None:
        self._mpv.volume = max(0, min(200, value))

    volume = Property(int, _get_volume, _set_volume, notify=volumeChanged)

    def _get_paused(self) -> bool:
        return bool(self._mpv.pause)

    def _set_paused(self, value: bool) -> None:
        self._mpv.pause = value

    paused = Property(bool, _get_paused, _set_paused, notify=pausedChanged)

    # ── Frame capture for Ambilight ───────────────────────────────────────────
    def _capture_frame(self) -> None:
        """Capture a raw video frame and emit it for colour analysis."""
        try:
            raw = self._mpv.command("screenshot-raw")
            if raw is None:
                return
            # raw is a dict with keys: w, h, stride, data (bytes)
            from PySide6.QtGui import QImage

            img = QImage(
                raw["data"],
                raw["w"],
                raw["h"],
                raw["stride"],
                QImage.Format.Format_RGB888,
            ).copy()  # .copy() detaches from the raw buffer
            self.frameReady.emit(img)
        except Exception:  # noqa: BLE001
            pass  # Frame capture is best-effort; never crash the player


class MpvRenderer(QQuickFramebufferObject.Renderer):
    """Render thread object: drives mpv's OpenGL rendering into a Qt FBO."""

    def __init__(self, player: mpv.MPV, item: QQuickFramebufferObject) -> None:
        super().__init__()
        self._player = player
        self._item = item
        self._ctx: mpv.MpvRenderContext | None = None

    def createFramebufferObject(self, size: Any) -> Any:  # type: ignore[override]
        fbo = super().createFramebufferObject(size)  # type: ignore[misc]
        self._init_render_context()
        return fbo

    def _init_render_context(self) -> None:
        if self._ctx is not None:
            return
        gl_ctx = QOpenGLContext.currentContext()
        if gl_ctx is None:
            return

        # MpvGlGetProcAddressFn = CFUNCTYPE(c_void_p, c_void_p, c_char_p)
        # Signature: (ctx_unused: c_void_p, name: c_char_p) -> c_void_p
        # Keep a reference to prevent GC of the ctypes callback.
        def _get_proc_addr(_ctx: Any, name: bytes) -> int:
            addr = gl_ctx.getProcAddress(name)
            return ctypes.cast(addr, ctypes.c_void_p).value or 0  # type: ignore[arg-type]

        self._proc_addr_fn = mpv.MpvGlGetProcAddressFn(_get_proc_addr)

        self._ctx = mpv.MpvRenderContext(
            self._player,
            "opengl",
            opengl_init_params={"get_proc_address": self._proc_addr_fn},
        )
        self._ctx.update_cb = self._item._renderRequest.emit  # thread-safe via QueuedConnection

    def render(self) -> None:  # type: ignore[override]
        if self._ctx is None:
            return
        fbo = self.framebufferObject()
        factor = 1  # TODO: handle device pixel ratio
        self._ctx.render(
            flip_y=False,
            opengl_fbo={
                "fbo": int(fbo.handle()),
                "w": int(fbo.width() * factor),
                "h": int(fbo.height() * factor),
            },
        )
