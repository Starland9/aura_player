"""Integration test for WhisperService — uses a mock to avoid model download."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from aura_player.ai.whisper_service import WhisperService, _write_srt


# ── _write_srt helper ─────────────────────────────────────────────────────────


class FakeSegment:
    def __init__(self, start: float, end: float, text: str) -> None:
        self.start = start
        self.end = end
        self.text = text


def test_write_srt_produces_valid_file(tmp_path: Path) -> None:
    segments = [
        FakeSegment(0.0, 2.5, "Hello"),
        FakeSegment(3.0, 5.8, " World"),
    ]
    out = tmp_path / "out.srt"
    _write_srt(segments, out)
    content = out.read_text(encoding="utf-8")

    assert "1\n" in content
    assert "2\n" in content
    assert "Hello" in content
    assert "World" in content
    assert "-->" in content


def test_write_srt_timestamp_format(tmp_path: Path) -> None:
    segments = [FakeSegment(3661.5, 3662.0, "Test")]
    out = tmp_path / "ts.srt"
    _write_srt(segments, out)
    content = out.read_text()
    # 3661.5 s = 1h 1m 1s 500ms
    assert "01:01:01,500" in content


# ── WhisperService with mocked faster-whisper ─────────────────────────────────


def test_whisper_service_emits_subtitles_ready(tmp_path: Path, qtbot) -> None:
    """WhisperService should emit subtitlesReady with the path to the .srt file."""
    fake_video = tmp_path / "video.mp4"
    fake_video.touch()

    fake_segment = FakeSegment(0.0, 1.0, "Bonjour")
    fake_info = MagicMock()

    with patch("aura_player.ai.whisper_service.WhisperModel") as MockModel:  # type: ignore[import-untyped]
        mock_instance = MagicMock()
        mock_instance.transcribe.return_value = ([fake_segment], fake_info)
        MockModel.return_value = mock_instance

        # We need faster_whisper available as a module name for the import inside worker
        import sys

        mock_fw = MagicMock()
        mock_fw.WhisperModel = MockModel
        sys.modules.setdefault("faster_whisper", mock_fw)

        service = WhisperService()
        with qtbot.waitSignal(service.subtitlesReady, timeout=10_000) as blocker:
            service.transcribe(str(fake_video))

        srt_path = blocker.args[0]
        assert Path(srt_path).exists()
        assert srt_path.endswith(".srt")
