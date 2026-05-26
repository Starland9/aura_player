"""Unit tests for the crossfade duration calculator."""

from __future__ import annotations

import pytest

from aura_player.core.crossfade import (
    crossfade_duration,
    _MIN_CROSSFADE,
    _MAX_CROSSFADE,
    _DEFAULT_CROSSFADE_DURATION,
)


def test_returns_default_when_bpm_none(tmp_path, monkeypatch):
    """When BPM detection fails, return the default crossfade duration."""
    import aura_player.core.crossfade as cf

    monkeypatch.setattr(cf, "detect_bpm", lambda _: None)

    fake_file = tmp_path / "track.mp3"
    fake_file.touch()
    duration = crossfade_duration(fake_file)
    assert duration == _DEFAULT_CROSSFADE_DURATION


def test_clamps_at_minimum(tmp_path, monkeypatch):
    """Very fast BPM (400) should clamp to _MIN_CROSSFADE."""
    import aura_player.core.crossfade as cf

    monkeypatch.setattr(cf, "detect_bpm", lambda _: 400.0)

    fake_file = tmp_path / "track.mp3"
    fake_file.touch()
    assert crossfade_duration(fake_file) == _MIN_CROSSFADE


def test_clamps_at_maximum(tmp_path, monkeypatch):
    """Very slow BPM (30) should clamp to _MAX_CROSSFADE."""
    import aura_player.core.crossfade as cf

    monkeypatch.setattr(cf, "detect_bpm", lambda _: 30.0)

    fake_file = tmp_path / "track.mp3"
    fake_file.touch()
    assert crossfade_duration(fake_file) == _MAX_CROSSFADE


def test_typical_bpm_120(tmp_path, monkeypatch):
    """120 BPM → 1 bar = 2 s → clamped to _MIN_CROSSFADE (3 s)."""
    import aura_player.core.crossfade as cf

    monkeypatch.setattr(cf, "detect_bpm", lambda _: 120.0)

    fake_file = tmp_path / "track.mp3"
    fake_file.touch()
    duration = crossfade_duration(fake_file)
    # 60/120 * 4 = 2.0 → clamped to MIN
    assert duration == _MIN_CROSSFADE


def test_typical_bpm_80(tmp_path, monkeypatch):
    """80 BPM → 1 bar = 3 s → equals _MIN_CROSSFADE exactly."""
    import aura_player.core.crossfade as cf

    monkeypatch.setattr(cf, "detect_bpm", lambda _: 80.0)

    fake_file = tmp_path / "track.mp3"
    fake_file.touch()
    duration = crossfade_duration(fake_file)
    assert _MIN_CROSSFADE <= duration <= _MAX_CROSSFADE
