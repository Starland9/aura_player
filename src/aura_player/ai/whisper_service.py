"""Local AI subtitle transcription using faster-whisper.

Runs in a QThread so the UI stays fully responsive during transcription.

Usage from QML/Python::

    service = WhisperService()
    service.subtitlesReady.connect(mpv_object.addSubtitle)
    service.errorOccurred.connect(show_error_toast)
    service.transcribe("/path/to/video.mp4")

The generated .srt file is saved next to the video file (or in /tmp if
the directory is not writable).
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal, Slot

# Model settings — tiny.int8 keeps RAM < 200 MB and runs on CPU only.
_MODEL_SIZE = "tiny"
_COMPUTE_TYPE = "int8"
_DEVICE = "cpu"


def _write_srt(segments: list, output_path: Path) -> None:
    """Write faster-whisper segment list to an .srt file."""

    def _fmt(seconds: float) -> str:
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds - int(seconds)) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    with output_path.open("w", encoding="utf-8") as f:
        for i, segment in enumerate(segments, start=1):
            f.write(f"{i}\n")
            f.write(f"{_fmt(segment.start)} --> {_fmt(segment.end)}\n")
            f.write(f"{segment.text.strip()}\n\n")


class _TranscribeWorker(QObject):
    """Worker that lives on a background QThread."""

    finished = Signal(str)  # path to generated .srt
    failed = Signal(str)  # error message
    progress = Signal(int)  # 0-100

    def __init__(self, media_path: str, model_size: str, compute_type: str) -> None:
        super().__init__()
        self._media_path = media_path
        self._model_size = model_size
        self._compute_type = compute_type

    @Slot()
    def run(self) -> None:
        try:
            from faster_whisper import WhisperModel  # type: ignore[import-untyped]

            self.progress.emit(5)
            model = WhisperModel(
                self._model_size,
                device=_DEVICE,
                compute_type=self._compute_type,
            )
            self.progress.emit(20)

            segments_generator, info = model.transcribe(
                self._media_path,
                beam_size=5,
                vad_filter=True,  # skip silent sections → faster
                vad_parameters={"min_silence_duration_ms": 500},
            )

            # Materialise the generator
            segments = list(segments_generator)
            self.progress.emit(80)

            # Determine output path
            media = Path(self._media_path)
            candidate = media.with_suffix(".srt")
            try:
                output_path = candidate
                output_path.touch()  # test writability
            except OSError:
                fd, tmp = tempfile.mkstemp(suffix=".srt")
                import os

                os.close(fd)
                output_path = Path(tmp)

            _write_srt(segments, output_path)
            self.progress.emit(100)
            self.finished.emit(str(output_path))

        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


class WhisperService(QObject):
    """Public API — manages the worker thread lifecycle.

    Signals:
        subtitlesReady(str)  — path to .srt file, ready to pass to mpv
        errorOccurred(str)   — human-readable error message
        progressUpdated(int) — 0..100 for a progress bar
        transcribing(bool)   — True while busy
    """

    subtitlesReady = Signal(str)
    errorOccurred = Signal(str)
    progressUpdated = Signal(int)
    transcribing = Signal(bool)

    def __init__(
        self,
        parent: QObject | None = None,
        model_size: str = _MODEL_SIZE,
        compute_type: str = _COMPUTE_TYPE,
    ) -> None:
        super().__init__(parent)
        self._model_size = model_size
        self._compute_type = compute_type
        self._thread: QThread | None = None
        self._worker: _TranscribeWorker | None = None

    @Slot(str)
    def transcribe(self, media_path: str) -> None:
        """Start transcription of *media_path* in a background thread.

        Does nothing if a transcription is already in progress.
        """
        if self._thread and self._thread.isRunning():
            return  # already busy

        self.transcribing.emit(True)
        self.progressUpdated.emit(0)

        self._thread = QThread(self)
        self._worker = _TranscribeWorker(media_path, self._model_size, self._compute_type)
        self._worker.moveToThread(self._thread)

        # Wire up signals
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.progress.connect(self.progressUpdated)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._cleanup)

        self._thread.start()

    def _on_finished(self, srt_path: str) -> None:
        self.transcribing.emit(False)
        self.subtitlesReady.emit(srt_path)

    def _on_failed(self, error: str) -> None:
        self.transcribing.emit(False)
        self.errorOccurred.emit(f"Whisper transcription failed: {error}")

    def _cleanup(self) -> None:
        if self._thread:
            self._thread.deleteLater()
            self._thread = None
        if self._worker:
            self._worker.deleteLater()
            self._worker = None
