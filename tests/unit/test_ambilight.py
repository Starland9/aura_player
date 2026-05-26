"""Unit tests for Ambilight colour extraction."""

from __future__ import annotations

import numpy as np
import pytest

from aura_player.core.ambilight import extract_dominant_colors


def _make_solid_bgr(r: int, g: int, b: int, w: int = 100, h: int = 100) -> np.ndarray:
    """Return a solid-colour BGR NumPy image."""
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[:, :] = (b, g, r)
    return img


def test_returns_k_colors() -> None:
    img = _make_solid_bgr(255, 0, 0)
    colors = extract_dominant_colors(img, k=3)
    assert len(colors) == 3


def test_dominant_color_red() -> None:
    """A solid red image should produce red as the dominant colour."""
    img = _make_solid_bgr(255, 0, 0)
    colors = extract_dominant_colors(img, k=1)
    c = colors[0]
    # Allow ±10 tolerance for K-Means quantisation artefacts
    assert c.red() > 200
    assert c.green() < 50
    assert c.blue() < 50


def test_dominant_color_blue() -> None:
    img = _make_solid_bgr(0, 0, 255)
    colors = extract_dominant_colors(img, k=1)
    c = colors[0]
    assert c.blue() > 200
    assert c.red() < 50


def test_fallback_on_empty_array() -> None:
    """An empty (zero-pixel) array must not raise."""
    empty = np.zeros((0, 0, 3), dtype=np.uint8)
    colors = extract_dominant_colors(empty)
    assert len(colors) >= 1
