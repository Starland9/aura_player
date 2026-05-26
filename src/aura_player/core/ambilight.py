"""Ambilight engine — extracts dominant colours from video frames or album art.

Runs in a dedicated QThread so colour extraction never blocks the UI thread.

Pipeline:
  MpvObject.frameReady(QImage)
      → AmbilightWorker._analyse(QImage)
          → OpenCV K-Means (k=3) on a 64×36 downscaled image
              → AmbilightWorker.colorsUpdated(list[QColor])
                  → AmbilightGlow.qml (RadialGradient update)
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import cv2
import numpy as np
from PySide6.QtCore import QObject, QThread, Signal, Slot
from PySide6.QtGui import QColor, QImage

if TYPE_CHECKING:
    pass

# ── Tuning constants ──────────────────────────────────────────────────────────
_THUMB_W = 64
_THUMB_H = 36
_K = 3  # number of dominant colours extracted
_KMEANS_ATTEMPTS = 3
_KMEANS_MAX_ITER = 10
_MIN_SATURATION = 30  # skip near-grey colours (HSV S, 0-255)


def _qimage_to_bgr(img: QImage) -> np.ndarray:
    """Convert a QImage (RGB888) to a NumPy BGR array for OpenCV."""
    img = img.convertToFormat(QImage.Format.Format_RGB888)
    ptr = img.bits()
    arr = np.frombuffer(ptr, dtype=np.uint8).reshape((img.height(), img.width(), 3))
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)


def extract_dominant_colors(source: QImage | np.ndarray, k: int = _K) -> list[QColor]:
    """Run K-Means on *source* and return the *k* dominant colours as QColor.

    Falls back to a deep-grey placeholder if extraction fails.
    """
    try:
        if isinstance(source, QImage):
            bgr = _qimage_to_bgr(source)
        else:
            bgr = source

        # Downscale to thumbnail to make K-Means fast (< 1 ms)
        thumb = cv2.resize(bgr, (_THUMB_W, _THUMB_H), interpolation=cv2.INTER_AREA)
        pixels = thumb.reshape(-1, 3).astype(np.float32)

        criteria = (
            cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
            _KMEANS_MAX_ITER,
            1.0,
        )
        _, labels, centers = cv2.kmeans(
            pixels, k, None, criteria, _KMEANS_ATTEMPTS, cv2.KMEANS_PP_CENTERS
        )

        # Sort by cluster size (most dominant first)
        counts = np.bincount(labels.flatten())
        order = np.argsort(-counts)
        sorted_centers = centers[order].astype(int)

        colors: list[QColor] = []
        for b, g, r in sorted_centers:
            color = QColor(int(r), int(g), int(b))
            colors.append(color)

        return colors if colors else [QColor("#1a1a2e")]

    except Exception:  # noqa: BLE001
        return [QColor("#1a1a2e")]


def extract_colors_from_image_file(path: str | Path) -> list[QColor]:
    """Extract dominant colours from a still image file (e.g., album art)."""
    bgr = cv2.imread(str(path))
    if bgr is None:
        return [QColor("#1a1a2e")]
    return extract_dominant_colors(bgr)


def extract_album_art_colors(audio_path: str | Path) -> list[QColor]:
    """Extract dominant colours from embedded album art in an audio file.

    Uses mutagen to read the cover art, then runs colour extraction.
    Returns a fallback colour list if no art is found.
    """
    try:
        import io
        from mutagen.id3 import ID3, APIC  # type: ignore[import-untyped]
        from mutagen.flac import FLAC, Picture  # type: ignore[import-untyped]
        from PIL import Image

        path = Path(audio_path)
        data: bytes | None = None

        if path.suffix.lower() in {".mp3", ".aac", ".m4a"}:
            tags = ID3(str(path))
            for tag in tags.values():
                if isinstance(tag, APIC):
                    data = tag.data
                    break
        elif path.suffix.lower() == ".flac":
            audio = FLAC(str(path))
            if audio.pictures:
                data = audio.pictures[0].data

        if data is None:
            return [QColor("#1a1a2e")]

        pil_img = Image.open(io.BytesIO(data)).convert("RGB")
        arr = np.array(pil_img, dtype=np.uint8)
        bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
        return extract_dominant_colors(bgr)

    except Exception:  # noqa: BLE001
        return [QColor("#1a1a2e")]


# ── Worker thread ─────────────────────────────────────────────────────────────


class AmbilightWorker(QObject):
    """Runs colour extraction on a background thread.

    Usage::

        worker = AmbilightWorker()
        thread = QThread()
        worker.moveToThread(thread)
        thread.start()

        mpv_object.frameReady.connect(worker.onFrameReady)
        worker.colorsUpdated.connect(ambilight_qml_proxy.setColors)
    """

    colorsUpdated = Signal(list)  # list[QColor]

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._frame_count = 0
        self._throttle = 1  # process every Nth frame (tune for perf)

    @Slot(object)
    def onFrameReady(self, img: QImage) -> None:
        """Slot connected to MpvObject.frameReady. Throttle + extract."""
        self._frame_count += 1
        if self._frame_count % self._throttle != 0:
            return
        colors = extract_dominant_colors(img)
        self.colorsUpdated.emit(colors)

    @Slot(str)
    def onAudioFileLoaded(self, path: str) -> None:
        """Called when an audio file is loaded — extract album art colours."""
        colors = extract_album_art_colors(path)
        self.colorsUpdated.emit(colors)
