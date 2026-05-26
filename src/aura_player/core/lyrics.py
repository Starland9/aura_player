"""LRC lyrics parser and Qt model.

Parses the standard .lrc format::

    [00:12.34] Some lyric line
    [01:05.00] Another line

Exposes data as a QAbstractListModel so LyricsView.qml can bind directly.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    Qt,
    Slot,
)

_TIMESTAMP_RE = re.compile(r"\[(\d{2}):(\d{2})\.(\d{2,3})\]")


@dataclass
class LyricLine:
    timestamp: float  # seconds
    text: str


def parse_lrc(path: str | Path) -> list[LyricLine]:
    """Parse a .lrc file and return a list of (timestamp, text) pairs, sorted by time."""
    lines: list[LyricLine] = []
    try:
        content = Path(path).read_text(encoding="utf-8", errors="replace")
        for raw_line in content.splitlines():
            for match in _TIMESTAMP_RE.finditer(raw_line):
                minutes = int(match.group(1))
                seconds = int(match.group(2))
                centis = int(match.group(3))
                ts = minutes * 60 + seconds + centis / (1000 if len(match.group(3)) == 3 else 100)
                text = _TIMESTAMP_RE.sub("", raw_line).strip()
                if text:
                    lines.append(LyricLine(timestamp=ts, text=text))
    except OSError:
        pass
    lines.sort(key=lambda x: x.timestamp)
    return lines


class LyricsModel(QAbstractListModel):
    """QAbstractListModel exposing parsed .lrc data to QML.

    Roles:
      TimestampRole → float (seconds)
      TextRole      → str
    """

    TimestampRole = Qt.UserRole + 1
    TextRole = Qt.UserRole + 2

    def __init__(self, parent=None) -> None:  # type: ignore[assignment]
        super().__init__(parent)
        self._lines: list[LyricLine] = []

    @Slot(str)
    def loadFile(self, path: str) -> None:
        self.beginResetModel()
        self._lines = parse_lrc(path)
        self.endResetModel()

    @Slot()
    def clear(self) -> None:
        self.beginResetModel()
        self._lines = []
        self.endResetModel()

    def currentIndex(self, position: float) -> int:
        """Return the index of the lyric line active at *position* seconds."""
        idx = 0
        for i, line in enumerate(self._lines):
            if line.timestamp <= position:
                idx = i
            else:
                break
        return idx

    # ── QAbstractListModel interface ──────────────────────────────────────────

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._lines)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> object:
        if not index.isValid() or not (0 <= index.row() < len(self._lines)):
            return None
        line = self._lines[index.row()]
        if role == self.TimestampRole:
            return line.timestamp
        if role in (self.TextRole, Qt.DisplayRole):
            return line.text
        return None

    def roleNames(self) -> dict[int, bytes]:
        return {
            self.TimestampRole: b"timestamp",
            self.TextRole: b"text",
        }
