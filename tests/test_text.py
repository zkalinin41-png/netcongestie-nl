from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "demo-site",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    ".cache",
    "node_modules",
    "test-results",
    "playwright-report",
}
SKIP_SUFFIXES = {".png", ".pyc", ".woff", ".woff2"}


def test_repository_has_no_em_dash() -> None:
    bad: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        if "assets" in path.parts and path.suffix == ".js":
            continue
        if b"\xe2\x80\x94" in path.read_bytes():
            bad.append(str(path.relative_to(ROOT)))
    assert bad == []
