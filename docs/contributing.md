# Contributing to Aura Player

Thank you for your interest in contributing!

## Getting started

```bash
git clone https://github.com/landryr/aura-player.git
cd aura-player
curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync
```

## Code style

We use **ruff** for linting and formatting.

```bash
uv run ruff check src/ tests/
uv run ruff format src/ tests/
```

All CI checks must pass before a PR is merged.

## Running tests

```bash
# Unit tests only (no libmpv or GPU required)
uv run pytest tests/unit/ -v

# All tests (requires libmpv, QT_QPA_PLATFORM=offscreen for CI)
QT_QPA_PLATFORM=offscreen uv run pytest -v
```

## Commit messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat(ambilight): increase K-Means to k=5 for richer gradients
fix(lyrics): handle empty .lrc files without raising
docs: update installation instructions for Fedora
```

## Pull request guidelines

1. One concern per PR
2. Tests for new behaviour
3. Update `CHANGELOG.md` under `[Unreleased]`
4. All CI checks green

## Architecture notes

- **Never block the Qt main thread.** Long tasks (colour extraction, Whisper) go in `QThread`.
- **QML-first UI.** Widget code is forbidden in the `ui/qml/` subtree.
- **No AI on startup.** AI models load only on explicit user action.
