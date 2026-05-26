"""Intelligent crossfade engine.

Uses aubio to detect the BPM of the *next* track so the crossfade duration
equals one musical bar (4 beats). The resulting overlap is clamped between
3 and 8 seconds.

The actual crossfade is achieved by scheduling the next mpv instance to start
playing while applying a volume ramp on both players, or alternatively by
using mpv's native af=crossfade filter (single instance approach).
"""

from __future__ import annotations

from pathlib import Path

import aubio  # type: ignore[import-untyped]
import numpy as np

# ── BPM detection ─────────────────────────────────────────────────────────────
_DEFAULT_CROSSFADE_DURATION = 5.0  # seconds, used when BPM detection fails
_MIN_CROSSFADE = 3.0
_MAX_CROSSFADE = 8.0
_HOP_SIZE = 512
_WIN_SIZE = 1024
_SAMPLE_RATE = 44100
_MAX_ANALYSIS_SECONDS = 60  # only analyse first 60 s to keep it fast


def detect_bpm(path: str | Path) -> float | None:
    """Return the BPM of the audio file, or None if detection fails.

    Analyses only the first *_MAX_ANALYSIS_SECONDS* of the file for speed.
    """
    try:
        source = aubio.source(str(path), _SAMPLE_RATE, _HOP_SIZE)
        tempo_detector = aubio.tempo("default", _WIN_SIZE, _HOP_SIZE, _SAMPLE_RATE)
        beats: list[float] = []
        max_frames = _SAMPLE_RATE * _MAX_ANALYSIS_SECONDS // _HOP_SIZE

        for _ in range(max_frames):
            samples, read = source()
            if tempo_detector(samples):
                beats.append(tempo_detector.get_last_s())
            if read < _HOP_SIZE:
                break

        if len(beats) < 4:
            return None

        # Inter-beat intervals
        ibis = np.diff(beats)
        median_ibi = float(np.median(ibis))
        if median_ibi <= 0:
            return None
        return 60.0 / median_ibi

    except Exception:  # noqa: BLE001
        return None


def crossfade_duration(next_track_path: str | Path) -> float:
    """Calculate the ideal crossfade duration for *next_track_path*.

    Returns duration in seconds, clamped to [_MIN_CROSSFADE, _MAX_CROSSFADE].
    """
    bpm = detect_bpm(next_track_path)
    if bpm is None or bpm <= 0:
        return _DEFAULT_CROSSFADE_DURATION
    # one musical bar = 4 beats
    bar_duration = (60.0 / bpm) * 4
    return float(np.clip(bar_duration, _MIN_CROSSFADE, _MAX_CROSSFADE))


# ── mpv audio filter helper ───────────────────────────────────────────────────


def build_crossfade_af(duration: float) -> str:
    """Return an mpv ``af=`` string for a soft fade-out on the current track.

    This is applied to the *current* player before loading the next track.
    The next track starts with a complementary fade-in.
    """
    # acrossfade requires FFmpeg's lavfi; we use a simpler volume ramp here
    # that's applied at the tail of the current track.
    return f"afade=t=out:st=0:d={duration:.2f}"
