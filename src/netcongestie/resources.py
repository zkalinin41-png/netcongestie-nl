"""Paths to files shipped inside the package."""

from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path
from typing import cast

from netcongestie.fetchers.http import FetchError


def package_path(*parts: str) -> Path:
    node = files("netcongestie")
    for part in parts:
        node = node.joinpath(part)
    if isinstance(node, Path):
        return node
    local = Path(__file__).resolve().parent.joinpath(*parts)
    if local.is_file() or local.is_dir():
        return local
    raise FetchError(f"Package file {'/'.join(parts)} is not available as a real path.")


def load_json_text(text: str) -> object:
    return cast(object, json.loads(text))


def load_json_bytes(data: bytes) -> object:
    return load_json_text(data.decode("utf-8"))


def load_manifest() -> dict[str, object]:
    payload = load_json_text(package_path("fixtures", "MANIFEST.json").read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise FetchError("Fixture manifest is not a JSON object.")
    return {str(key): value for key, value in payload.items()}
