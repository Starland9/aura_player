"""FramelessWindow — borderless Qt Quick window with platform transparency.

Wraps QQmlApplicationEngine to:
  1. Set Qt.FramelessWindowHint on the root window once QML is loaded.
  2. Apply the OS-native transparency effect (Mica / Vibrancy / dark).
  3. Expose window-management slots to QML (move, resize, minimise, etc.)
"""

from __future__ import annotations

from PySide6.QtCore import QObject, QPoint, QSize, Slot
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtCore import Qt

from aura_player.ui.platform import apply_platform_effect


class FramelessWindow(QObject):
    """Helper object exposed to QML as ``AppWindow``.

    QML calls::

        AppWindow.startDrag(mouseX, mouseY)   // begin window drag
        AppWindow.minimise()
        AppWindow.toggleMaximise()
        AppWindow.close()
        AppWindow.setSize(w, h)
    """

    def __init__(self, engine: QQmlApplicationEngine) -> None:
        super().__init__()
        self._engine = engine
        self._drag_origin: QPoint | None = None
        self._window: QQuickWindow | None = None

        # Connect to objectCreated so we get the root window after QML loads
        engine.objectCreated.connect(self._on_object_created)

    def _on_object_created(self, obj: QObject, url: object) -> None:  # noqa: ARG002
        if obj is None:
            return
        window = self._engine.rootObjects()[0]
        if not isinstance(window, QQuickWindow):
            return
        self._window = window

        # Remove OS window decorations
        window.setFlag(Qt.FramelessWindowHint, True)
        # Required for transparency to work
        window.setFlag(Qt.Window, True)

        effect = apply_platform_effect(window)
        print(f"[AuraPlayer] Platform effect applied: {effect}")

    # ── QML-callable slots ────────────────────────────────────────────────────

    @Slot(int, int)
    def startDrag(self, mouse_x: int, mouse_y: int) -> None:
        """Record start position for manual window dragging."""
        if self._window:
            self._drag_origin = self._window.position() - QPoint(mouse_x, mouse_y)

    @Slot(int, int)
    def drag(self, global_x: int, global_y: int) -> None:
        if self._window and self._drag_origin:
            self._window.setPosition(QPoint(global_x, global_y) + self._drag_origin)

    @Slot()
    def minimise(self) -> None:
        if self._window:
            self._window.showMinimized()

    @Slot()
    def toggleMaximise(self) -> None:
        if not self._window:
            return
        if self._window.visibility() == QQuickWindow.Maximized:
            self._window.showNormal()
        else:
            self._window.showMaximized()

    @Slot()
    def close(self) -> None:
        if self._window:
            self._window.close()

    @Slot(int, int)
    def setSize(self, width: int, height: int) -> None:
        if self._window:
            self._window.resize(QSize(width, height))
