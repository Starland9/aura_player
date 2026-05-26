"""Auto-framerate module.

Adjusts the monitor refresh rate to match the video's frame rate, eliminating
3:2 pulldown judder on 24 fps cinema content.

Platform support:
  Linux  : xrandr (X11) — best-effort, Wayland unsupported
  Windows: ChangeDisplaySettingsEx via ctypes
  macOS  : CGDisplaySetDisplayMode via ctypes / quartz

The caller should always handle RuntimeError (unsupported) and OSError
(permission denied) gracefully.
"""

from __future__ import annotations

import platform
import subprocess
from typing import NamedTuple


class DisplayMode(NamedTuple):
    width: int
    height: int
    refresh_rate: float


def _closest_supported_rate(target_fps: float, supported: list[float]) -> float | None:
    """Return the supported refresh rate closest to *target_fps*."""
    if not supported:
        return None
    # Prefer exact multiples (e.g., 120 Hz for 24 fps)
    candidates = [
        (abs(r - target_fps * round(r / target_fps)), r) for r in supported if r >= target_fps
    ]
    if not candidates:
        candidates = [(abs(r - target_fps), r) for r in supported]
    candidates.sort()
    return candidates[0][1] if candidates else None


# ── Linux / X11 ───────────────────────────────────────────────────────────────


def _linux_get_current_mode() -> DisplayMode | None:
    try:
        result = subprocess.run(
            ["xrandr", "--current"],
            capture_output=True,
            text=True,
            check=True,
            timeout=3,
        )
        for line in result.stdout.splitlines():
            if "*" in line and "+" in line:
                parts = line.split()
                res = parts[0].split("x")
                rate = float(parts[1].replace("*", "").replace("+", ""))
                return DisplayMode(int(res[0]), int(res[1]), rate)
    except Exception:  # noqa: BLE001
        pass
    return None


def _linux_set_refresh_rate(target_fps: float) -> bool:
    """Set the refresh rate via xrandr. Returns True on success."""
    try:
        # Get supported rates for the connected output
        result = subprocess.run(
            ["xrandr"],
            capture_output=True,
            text=True,
            check=True,
            timeout=3,
        )
        output_name: str | None = None
        current_res: str | None = None
        supported_rates: list[float] = []

        for line in result.stdout.splitlines():
            if " connected" in line:
                output_name = line.split()[0]
            elif output_name and "*" in line:
                parts = line.split()
                current_res = parts[0] if "x" in parts[0] else current_res
                supported_rates = [
                    float(p.replace("*", "").replace("+", ""))
                    for p in parts[1:]
                    if p.replace("*", "").replace("+", "").replace(".", "").isdigit()
                ]

        if not output_name or not current_res or not supported_rates:
            return False

        best = _closest_supported_rate(target_fps, supported_rates)
        if best is None:
            return False

        subprocess.run(
            ["xrandr", "--output", output_name, "--mode", current_res, "--rate", str(best)],
            check=True,
            timeout=5,
        )
        return True
    except Exception:  # noqa: BLE001
        return False


# ── Windows ───────────────────────────────────────────────────────────────────


def _windows_set_refresh_rate(target_fps: float) -> bool:
    """Set display refresh rate via Win32 ChangeDisplaySettingsEx."""
    try:
        import ctypes
        import ctypes.wintypes as wintypes

        DEVMODE_SIZE = 220

        class DEVMODEW(ctypes.Structure):
            _fields_ = [
                ("dmDeviceName", ctypes.c_wchar * 32),
                ("dmSpecVersion", wintypes.WORD),
                ("dmDriverVersion", wintypes.WORD),
                ("dmSize", wintypes.WORD),
                ("dmDriverExtra", wintypes.WORD),
                ("dmFields", wintypes.DWORD),
                ("dmPositionX", ctypes.c_long),
                ("dmPositionY", ctypes.c_long),
                ("dmDisplayOrientation", wintypes.DWORD),
                ("dmDisplayFixedOutput", wintypes.DWORD),
                ("dmColor", ctypes.c_short),
                ("dmDuplex", ctypes.c_short),
                ("dmYResolution", ctypes.c_short),
                ("dmTTOption", ctypes.c_short),
                ("dmCollate", ctypes.c_short),
                ("dmFormName", ctypes.c_wchar * 32),
                ("dmLogPixels", wintypes.WORD),
                ("dmBitsPerPel", wintypes.DWORD),
                ("dmPelsWidth", wintypes.DWORD),
                ("dmPelsHeight", wintypes.DWORD),
                ("dmDisplayFlags", wintypes.DWORD),
                ("dmDisplayFrequency", wintypes.DWORD),
                ("dmICMMethod", wintypes.DWORD),
                ("dmICMIntent", wintypes.DWORD),
                ("dmMediaType", wintypes.DWORD),
                ("dmDitherType", wintypes.DWORD),
                ("dmReserved1", wintypes.DWORD),
                ("dmReserved2", wintypes.DWORD),
                ("dmPanningWidth", wintypes.DWORD),
                ("dmPanningHeight", wintypes.DWORD),
            ]

        dm = DEVMODEW()
        dm.dmSize = ctypes.sizeof(DEVMODEW)
        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        if not user32.EnumDisplaySettingsW(None, -1, ctypes.byref(dm)):
            return False
        dm.dmDisplayFrequency = int(round(target_fps))
        dm.dmFields = 0x400000  # DM_DISPLAYFREQUENCY
        result = user32.ChangeDisplaySettingsExW(None, ctypes.byref(dm), None, 0, None)
        return result == 0  # DISP_CHANGE_SUCCESSFUL
    except Exception:  # noqa: BLE001
        return False


# ── macOS ─────────────────────────────────────────────────────────────────────


def _macos_set_refresh_rate(target_fps: float) -> bool:
    """Attempt to set the display refresh rate on macOS via Quartz."""
    try:
        import ctypes

        quartz = ctypes.cdll.LoadLibrary(
            "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices"
        )
        # This is best-effort; full implementation requires CGDisplayCopyAllDisplayModes
        # and is out of scope for the current alpha. Log intent and return False.
        return False  # noqa: SIM103
    except Exception:  # noqa: BLE001
        return False


# ── Public API ────────────────────────────────────────────────────────────────


def set_refresh_rate_for_video(video_fps: float) -> bool:
    """Adjust the system display refresh rate to match *video_fps*.

    Returns True if the rate was successfully changed.
    Raises nothing — all errors are swallowed and False is returned.
    """
    system = platform.system()
    if system == "Linux":
        return _linux_set_refresh_rate(video_fps)
    elif system == "Windows":
        return _windows_set_refresh_rate(video_fps)
    elif system == "Darwin":
        return _macos_set_refresh_rate(video_fps)
    return False
