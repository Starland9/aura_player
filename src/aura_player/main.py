"""Entry point for Aura Player."""

from __future__ import annotations

import locale
import sys
from pathlib import Path

# libmpv requires C locale for numeric formatting
locale.setlocale(locale.LC_NUMERIC, "C")

from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtCore import QUrl

from aura_player.ui.app_window import FramelessWindow
from aura_player.core.player import MpvObject
import aura_player.ui.resources_rc  # noqa: F401 — registers qrc:/icons/*


def main() -> None:
    # Ensure high-DPI is handled by Qt
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        # type: ignore[attr-defined]
        __import__(
            "PySide6.QtCore", fromlist=["Qt"]
        ).Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QGuiApplication(sys.argv)
    app.setApplicationName("Aura Player")
    app.setApplicationVersion("0.1.0")
    app.setOrganizationName("AuraPlayer")

    # Register QML types
    MpvObject.register_qml_type()

    engine = QQmlApplicationEngine()

    # Expose the window helper to QML context
    window = FramelessWindow(engine)
    engine.rootContext().setContextProperty("AppWindow", window)

    qml_path = Path(__file__).parent / "ui" / "qml" / "main.qml"
    engine.load(QUrl.fromLocalFile(str(qml_path)))

    if not engine.rootObjects():
        sys.exit(1)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
