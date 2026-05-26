"""conftest.py — shared pytest fixtures."""

from __future__ import annotations

import pytest


@pytest.fixture(scope="session")
def qapp_args():
    """Provide minimal QApplication arguments for pytest-qt."""
    return ["--platform", "offscreen"]
