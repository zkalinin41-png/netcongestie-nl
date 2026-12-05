from __future__ import annotations

import json
from pathlib import Path

import jsonschema  # type: ignore[import-untyped]

from netcongestie.api_v1 import API_VERSION, SITE
from netcongestie.pipeline import run_build, run_fetch
from netcongestie.resources import package_path


def test_v1_files_match_the_schema(tmp_path: Path) -> None:
    run_fetch(tmp_path, demo=True)
    run_build(tmp_path)
    root = tmp_path / "api" / "v1"
    schema = json.loads(package_path("schemas", "api-v1.schema.json").read_text(encoding="utf-8"))
    published = json.loads((root / "schema.json").read_text(encoding="utf-8"))
    assert published == schema

    index = _load(root / "index.json")
    meta = _load(root / "meta.json")
    postcodes = _load(root / "postcodes.json")
    changes = _load(root / "changes.json")
    _check(index, schema, "index")
    _check(meta, schema, "meta")
    _check(postcodes, schema, "postcodes")
    _check(changes, schema, "changes")

    assert index["api_version"] == API_VERSION
    base = index["base_url"]
    assert isinstance(base, str) and base.endswith("/api/v1/")
    listed = postcodes["postcodes"]
    assert isinstance(listed, dict)
    hits = listed["7471"]
    assert isinstance(hits, list)
    coteq = next(
        item for item in hits if isinstance(item, dict) and item.get("operator") == "Coteq"
    )
    assert isinstance(coteq, dict)
    assert coteq["id"] == "pc4:7471:Coteq"
    assert coteq["slug"] == "pc4-7471-coteq"
    area = _load(root / "areas" / "pc4-7471-coteq.json")
    _check(area, schema, "area")
    assert area["url"] == coteq["url"]
    assert area["map_url"] == f"{SITE}#area=pc4%3A7471%3ACoteq"
    offtake = area["offtake"]
    feed_in = area["feed_in"]
    assert isinstance(offtake, dict) and isinstance(feed_in, dict)
    assert offtake["status"] == "yellow"
    assert offtake["queue_mw"] is not None or feed_in["queue_mw"] is not None
    operators = meta["operators"]
    sources = meta["sources"]
    assert isinstance(operators, list) and "Coteq" in operators
    assert isinstance(sources, list)
    assert any(isinstance(source, dict) and source.get("license") for source in sources)
    assert meta["attribution"]


def _load(path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(payload, dict)
    return payload


def _check(instance: dict[str, object], schema: dict[str, object], name: str) -> None:
    defs = schema["$defs"]
    assert isinstance(defs, dict)
    body = defs[name]
    assert isinstance(body, dict)
    jsonschema.validate(instance, {"$defs": defs, **body})
