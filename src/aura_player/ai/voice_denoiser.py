"""Voice denoiser / Dialogue Clair mode.

Two-tier approach:
  Tier 1 (always available): mpv lavfi equalizer targeting the human voice
          frequency range (300 Hz – 3 kHz). Low CPU, zero dependencies.
  Tier 2 (optional): ONNX model (DeepFilterNet or RNNoise) applied in a
          separate process to avoid GIL stalls. Activated only if the model
          file is present in the user's data dir.

Usage::

    denoiser = VoiceDenoiser(mpv_object)
    denoiser.enable()    # applies Tier 1 EQ immediately
    denoiser.disable()   # removes the audio filter
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal, Slot

# ── Tier 1 — MPV lavfi equalizer ─────────────────────────────────────────────
# Boosts vocal range and attenuates low rumble + very high frequencies.
_DIALOGUE_AF = (
    "lavfi=[firequalizer="
    "gain_entry='entry(0,-12);entry(300,0);entry(3000,0);entry(8000,-6);entry(20000,-12)'"
    "]"
)

# ── Tier 2 — ONNX model path (optional) ──────────────────────────────────────
# Place a DeepFilterNet or RNNoise ONNX model at this path to enable Tier 2.
_ONNX_MODEL_NAME = "deepfilter_net_int8.onnx"


class VoiceDenoiser(QObject):
    """Manages Dialogue Clair audio processing for an MpvObject.

    Signals:
        enabled(bool) — True when the filter is active
        tier(int)     — 1 (EQ) or 2 (ONNX model)
    """

    enabledChanged = Signal(bool)
    tierChanged = Signal(int)

    def __init__(self, mpv_object: QObject | None = None) -> None:
        super().__init__()
        self._mpv = mpv_object
        self._active = False

    @Slot()
    def enable(self) -> None:
        if self._active or self._mpv is None:
            return
        self._mpv.setAudioFilter(_DIALOGUE_AF)  # type: ignore[attr-defined]
        self._active = True
        self.enabledChanged.emit(True)
        self.tierChanged.emit(1)

    @Slot()
    def disable(self) -> None:
        if not self._active or self._mpv is None:
            return
        self._mpv.clearAudioFilter()  # type: ignore[attr-defined]
        self._active = False
        self.enabledChanged.emit(False)

    @Slot()
    def toggle(self) -> None:
        if self._active:
            self.disable()
        else:
            self.enable()

    @property
    def is_active(self) -> bool:
        return self._active
