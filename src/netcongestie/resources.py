"""Paths to files shipped inside the package, and JSON helpers."""

from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path
from typing import cast

from netcongestie.errors import DataError


def package_path(*parts: str) -> Path:
    node = files("netcongestie")
    for part in parts:
        node = node.joinpath(part)
    if isinstance(node, Path):
        return node
    local = Path(__file__).resolve().parent.joinpath(*parts)
    if local.is_file() or local.is_dir():
        return local
    raise DataError(f"Package file {'/'.join(parts)} is not available as a real path.")


def load_json_text(text: str, *, source: str | None = None) -> object:
    try:
        return cast(object, json.loads(text))
    except json.JSONDecodeError as exc:
        where = f" in {source}" if source else ""
        raise DataError(
            f"Invalid JSON{where}: {exc.msg} (line {exc.lineno}, column {exc.colno})."
        ) from exc


def load_json_bytes(data: bytes, *, source: str | None = None) -> object:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        where = f" from {source}" if source else ""
        raise DataError(f"Response{where} is not valid UTF-8.") from exc
    return load_json_text(text, source=source)


def dump_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def load_manifest() -> dict[str, object]:
    payload = load_json_text(package_path("fixtures", "MANIFEST.json").read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise DataError("Fixture manifest is not a JSON object.")
    return {str(key): value for key, value in payload.items()}
