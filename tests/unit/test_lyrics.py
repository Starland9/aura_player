"""Unit tests for the LRC lyrics parser."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from aura_player.core.lyrics import LyricLine, parse_lrc


@pytest.fixture()
def lrc_file(tmp_path: Path) -> Path:
    content = textwrap.dedent("""\
        [00:05.00] Hello world
        [00:12.50] Second line
        [01:03.80] Third line after a minute
        [invalid line without timestamp]
    """)
    p = tmp_path / "test.lrc"
    p.write_text(content, encoding="utf-8")
    return p


def test_parse_lrc_count(lrc_file: Path) -> None:
    lines = parse_lrc(lrc_file)
    assert len(lines) == 3


def test_parse_lrc_timestamps(lrc_file: Path) -> None:
    lines = parse_lrc(lrc_file)
    assert lines[0].timestamp == pytest.approx(5.0)
    assert lines[1].timestamp == pytest.approx(12.50)
    assert lines[2].timestamp == pytest.approx(63.80)


def test_parse_lrc_text(lrc_file: Path) -> None:
    lines = parse_lrc(lrc_file)
    assert lines[0].text == "Hello world"
    assert lines[1].text == "Second line"
    assert lines[2].text == "Third line after a minute"


def test_parse_lrc_sorted(lrc_file: Path) -> None:
    """Lines must always be returned sorted by timestamp."""
    lines = parse_lrc(lrc_file)
    timestamps = [line.timestamp for line in lines]
    assert timestamps == sorted(timestamps)


def test_parse_lrc_missing_file() -> None:
    """A missing file returns an empty list without raising."""
    lines = parse_lrc("/nonexistent/path/file.lrc")
    assert lines == []


def test_parse_lrc_empty_file(tmp_path: Path) -> None:
    p = tmp_path / "empty.lrc"
    p.write_text("", encoding="utf-8")
    assert parse_lrc(p) == []
