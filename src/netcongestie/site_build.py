"""Write the static JSON API and the map page."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from netcongestie.resources import package_path
from netcongestie.store import load_current_dataset_json

_BADGE = re.compile(r"data_snapshot-\d{4}--\d{2}--\d{2}-2f6f4e")


def build_site(root: Path) -> Path:
    payload = load_current_dataset_json(root)
    demo = payload.get("demo") is True
    output = root if demo else root / "docs"
    output.mkdir(parents=True, exist_ok=True)
    api = output / "api"
    operators = api / "operators"
    operators.mkdir(parents=True, exist_ok=True)

    records = payload.get("records")
    if not isinstance(records, list):
        raise FileNotFoundError("Snapshot has no records array.")
    typed_records = [item for item in records if isinstance(item, dict)]

    _write(api / "latest.json", payload)
    _write(api / "meta.json", _meta(payload, typed_records))
    _write(api / "map.json", _map(payload, typed_records))
    for slug, group in _by_operator(typed_records).items():
        body = dict(payload)
        body["records"] = group
        body["counts"] = {"records": len(group), "operator_file": slug}
        _write(operators / f"{slug}.json", body)

    _copy_static(output)
    (output / ".nojekyll").write_text("", encoding="utf-8")
    if not demo:
        _refresh_badge(root / "README.md", payload.get("retrieved_at"))
    print(f"Built site at {output}")
    return output


def _meta(payload: dict[str, object], records: list[dict[str, object]]) -> dict[str, object]:
    files: dict[str, str] = {}
    for record in records:
        operator = record.get("operator")
        if isinstance(operator, str):
            files[operator] = f"operators/{_slug(operator)}.json"
    return {
        "schema_version": payload.get("schema_version"),
        "dataset": "netcongestie-nl",
        "retrieved_at": payload.get("retrieved_at"),
        "content_hash": payload.get("content_hash"),
        "demo": payload.get("demo"),
        "demo_note": payload.get("demo_note"),
        "indicative": payload.get("indicative"),
        "attribution": payload.get("attribution"),
        "counts": payload.get("counts"),
        "warnings": payload.get("warnings"),
        "sources": payload.get("sources"),
        "files": {
            "latest": "latest.json",
            "map": "map.json",
            "operators": dict(sorted(files.items())),
        },
    }


def _map(payload: dict[str, object], records: list[dict[str, object]]) -> dict[str, object]:
    points: dict[tuple[str, str], dict[str, object]] = {}
    for record in records:
        if record.get("area_type") != "postcode4":
            continue
        lat = record.get("lat")
        lon = record.get("lon")
        if isinstance(lat, bool) or isinstance(lon, bool):
            continue
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            continue
        area_id = record.get("area_id")
        operator = record.get("operator")
        if not isinstance(area_id, str) or not isinstance(operator, str):
            continue
        point = points.setdefault(
            (area_id, operator),
            {
                "pc4": area_id,
                "op": operator,
                "name": record.get("area_name"),
                "mun": record.get("municipality"),
                "prov": record.get("province"),
                "lat": record.get("lat"),
                "lon": record.get("lon"),
                "n": record.get("pc6_count"),
                "af": None,
                "in": None,
                "af_counts": None,
                "in_counts": None,
            },
        )
        if record.get("direction") == "offtake":
            point["af"] = record.get("status_code")
            point["af_counts"] = record.get("status_counts")
            point["n"] = record.get("pc6_count")
        elif record.get("direction") == "feed_in":
            point["in"] = record.get("status_code")
            point["in_counts"] = record.get("status_counts")
    ordered = [points[key] for key in sorted(points)]
    operators = sorted({str(point["op"]) for point in ordered})
    return {
        "retrieved_at": payload.get("retrieved_at"),
        "demo": payload.get("demo"),
        "demo_note": payload.get("demo_note"),
        "indicative": True,
        "attribution": payload.get("attribution"),
        "source_url": "https://data.partnersinenergie.nl/api/download/congestie_pc6.csv",
        "license": "Energie Dataportaal open-omgeving gebruiksvoorwaarden (2025-04-17)",
        "license_url": "https://data.partnersinenergie.nl/support/juridisch/algemene-gebruiksvoorwaarden/",
        "geometry_attribution": (
            "Centraal Bureau voor de Statistiek (CBS). "
            "CBS Postcode4 statistieken 2024 via PDOK. CC BY 4.0."
        ),
        "geometry_license_url": "https://creativecommons.org/licenses/by/4.0/",
        "operators": operators,
        "points": ordered,
    }


def _by_operator(records: list[dict[str, object]]) -> dict[str, list[dict[str, object]]]:
    grouped: dict[str, list[dict[str, object]]] = {}
    for record in records:
        operator = record.get("operator")
        if not isinstance(operator, str):
            continue
        grouped.setdefault(_slug(operator), []).append(record)
    return dict(sorted(grouped.items()))


def _slug(value: str) -> str:
    chars = [char.lower() if char.isalnum() else "-" for char in value]
    slug = "".join(chars).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug or "unknown"


def _copy_static(output: Path) -> None:
    site = package_path("site")
    for name in ("index.html", "app.js", "style.css"):
        shutil.copyfile(site / name, output / name)
    vendor_src = site / "vendor"
    vendor_dst = output / "vendor"
    if vendor_dst.exists():
        shutil.rmtree(vendor_dst)
    shutil.copytree(vendor_src, vendor_dst)


def _write(path: Path, payload: dict[str, object]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def _refresh_badge(readme: Path, retrieved_at: object) -> None:
    if not readme.is_file() or not isinstance(retrieved_at, str) or len(retrieved_at) < 10:
        return
    day = retrieved_at[:10].replace("-", "--")
    text = readme.read_text(encoding="utf-8")
    updated = _BADGE.sub(f"data_snapshot-{day}-2f6f4e", text, count=1)
    if updated != text:
        readme.write_text(updated, encoding="utf-8")
