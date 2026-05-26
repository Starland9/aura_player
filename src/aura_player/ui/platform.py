"""Platform-specific transparent/frosted-glass window effects.

Applies the best available effect per OS:
  - Windows 11 : DWM Mica (DWMWA_MICA_EFFECT) via ctypes
  - macOS       : NSVisualEffectView Vibrancy (best-effort via PyObjC)
  - Linux / other: Semi-transparent dark background (#0d0d0d) with Qt attribute

The window must already have Qt.FramelessWindowHint set before calling these.
"""

from __future__ import annotations

import platform
import sys
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

if TYPE_CHECKING:
    from PySide6.QtQuick import QQuickWindow


def apply_platform_effect(window: "QQuickWindow") -> str:
    """Apply the best available transparency effect to *window*.

    Returns a string describing which effect was applied, for logging.
    """
    system = platform.system()
    if system == "Windows":
        return _apply_mica(window)
    elif system == "Darwin":
        return _apply_vibrancy(window)
    else:
        return _apply_dark_fallback(window)


# ── Windows 11 — Mica ────────────────────────────────────────────────────────


def _apply_mica(window: "QQuickWindow") -> str:
    """Enable DWM Mica effect on Windows 11 22H2+ (build ≥ 22621)."""
    try:
        import ctypes
        import ctypes.wintypes as wintypes

        hwnd = int(window.winId())  # type: ignore[arg-type]
        dwmapi = ctypes.windll.LoadLibrary("dwmapi")  # type: ignore[attr-defined]

        # DWMWA_MICA_EFFECT = 1029  (Windows 11 22H2+)
        DWMWA_MICA_EFFECT = 1029
        value = ctypes.c_int(1)
        result = dwmapi.DwmSetWindowAttribute(
            hwnd,
            DWMWA_MICA_EFFECT,
            ctypes.byref(value),
            ctypes.sizeof(value),
        )
        if result == 0:
            # Also set DWMWA_SYSTEMBACKDROP_TYPE = 2 (Mica) for newer builds
            DWMWA_SYSTEMBACKDROP_TYPE = 38
            backdrop = ctypes.c_int(2)
            dwmapi.DwmSetWindowAttribute(
                hwnd,
                DWMWA_SYSTEMBACKDROP_TYPE,
                ctypes.byref(backdrop),
                ctypes.sizeof(backdrop),
            )
            return "mica"
    except Exception:  # noqa: BLE001
        pass
    # Fall back to Acrylic / dark
    return _apply_dark_fallback(window)


# ── macOS — Vibrancy ─────────────────────────────────────────────────────────


def _apply_vibrancy(window: "QQuickWindow") -> str:
    """Attempt NSVisualEffectView Vibrancy on macOS using PyObjC."""
    try:
        import objc  # type: ignore[import-untyped]
        from AppKit import NSView, NSVisualEffectView, NSVisualEffectBlendingMode  # type: ignore[import-untyped]

        ns_window_ptr = int(window.winId())  # type: ignore[arg-type]
        # Wrap the raw pointer as an NSWindow
        ns_window = objc.objc_object(c_void_p=ns_window_ptr)  # type: ignore[call-arg]
        content_view = ns_window.contentView()

        effect_view = NSVisualEffectView.alloc().initWithFrame_(content_view.bounds())
        effect_view.setAutoresizingMask_(18)  # width + height sizable
        effect_view.setBlendingMode_(NSVisualEffectBlendingMode.behindWindow)
        effect_view.setState_(1)  # NSVisualEffectStateActive
        content_view.addSubview_positioned_relativeTo_(effect_view, 0, None)
        return "vibrancy"
    except Exception:  # noqa: BLE001
        pass
    return _apply_dark_fallback(window)


# ── Universal dark fallback ───────────────────────────────────────────────────


def _apply_dark_fallback(window: "QQuickWindow") -> str:
    """Set semi-transparent background via Qt attributes (Linux / unsupported OS)."""
    window.setColor(Qt.transparent)  # type: ignore[arg-type]
    # The actual dark radial gradient is rendered by AmbilightGlow.qml
    return "dark-fallback"
