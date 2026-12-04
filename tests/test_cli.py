from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import pytest

from netcongestie.cli import main


def test_demo_is_offline_and_builds_a_site(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def explode(*_args: object, **_kwargs: object) -> bytes:
        raise AssertionError("demo mode tried to use the network")

    monkeypatch.setattr(urllib.request, "urlopen", explode)
    code = main(["--demo", "--root", str(tmp_path)])
    assert code == 0
    map_path = tmp_path / "api" / "map.json"
    latest = tmp_path / "api" / "latest.json"
    meta = tmp_path / "api" / "meta.json"
    index = tmp_path / "index.html"
    assert index.is_file()
    assert (tmp_path / "vendor" / "leaflet.js").is_file()
    payload = json.loads(map_path.read_text(encoding="utf-8"))
    assert payload["demo"] is True
    note = str(payload["demo_note"]).lower()
    assert "recorded" in note
    assert payload["points"]
    operators = {point["op"] for point in payload["points"]}
    assert {"Liander", "Enexis", "Stedin", "Coteq", "Rendo", "Westland"} <= operators
    latest_payload = json.loads(latest.read_text(encoding="utf-8"))
    assert latest_payload["indicative"] is True
    meta_payload = json.loads(meta.read_text(encoding="utf-8"))
    assert "capaciteitskaart_pc6" in {item["id"] for item in meta_payload["sources"]}
    assert (tmp_path / "api" / "operators" / "liander.json").is_file()
    assert (tmp_path / "api" / "operators" / "coteq-enexis.json").is_file()


def test_help_without_command() -> None:
    assert main([]) == 2
