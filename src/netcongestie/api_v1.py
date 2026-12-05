"""Stable JSON files published at /api/v1/ on GitHub Pages.

The paths and field names in this module are the v1 contract. Consumers pin
the release tag. This package does not call any other project.
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from netcongestie.resources import dump_json, package_path
from netcongestie.supply import link_supply_id, supply_ids, supply_stats
from netcongestie.textutil import as_str, slugify

API_VERSION = "1.0.0"
SITE = "https://zkalinin41-png.github.io/netcongestie-nl/"
BASE = f"{SITE}api/v1/"
_CHANGE_CAP = 100


def write_api_v1(
    output: Path,
    records: list[dict[str, object]],
    history: dict[str, object],
    payload: dict[str, object],
) -> None:
    areas = build_areas(records, history, payload)
    root = output / "api" / "v1"
    area_dir = root / "areas"
    area_dir.mkdir(parents=True, exist_ok=True)
    for area in areas:
        dump_json(area_dir / f"{area['slug']}.json", area)
    retrieved = as_str(payload.get("retrieved_at"))
    dump_json(root / "index.json", _index(retrieved, len(areas)))
    dump_json(root / "meta.json", _meta(payload, records))
    dump_json(root / "postcodes.json", _postcodes(areas))
    dump_json(root / "changes.json", _changes(history, areas))
    schema = package_path("schemas", "api-v1.schema.json").read_text(encoding="utf-8")
    (root / "schema.json").write_text(schema, encoding="utf-8")


def build_areas(
    records: list[dict[str, object]],
    history: dict[str, object],
    payload: dict[str, object],
) -> list[dict[str, object]]:
    ids = supply_ids(records)
    stats = supply_stats(records)
    grouped: dict[str, dict[str, object]] = {}
    for record in records:
        area_type = as_str(record.get("area_type"))
        area_id = as_str(record.get("area_id"))
        operator = as_str(record.get("operator"))
        direction = as_str(record.get("direction"))
        if area_type not in {"postcode4", "supply_area"} or not area_id or not operator:
            continue
        if direction not in {"offtake", "feed_in"}:
            continue
        year = record.get("year") if area_type == "supply_area" else None
        year_token = _year_token(year) if area_type == "supply_area" else ""
        key = (
            f"supply:{area_id}:{year_token}:{operator}"
            if area_type == "supply_area"
            else f"pc4:{area_id}:{operator}"
        )
        area = grouped.setdefault(key, _blank(key, record, payload, year))
        linked = as_str(record.get("supply_area_id"))
        if linked not in ids:
            linked = link_supply_id(record.get("area_name"), ids)
        if linked and not as_str(area.get("supply_area_id")):
            area["supply_area_id"] = linked
        supply = stats.get((linked, direction)) if linked else None
        if area_type == "supply_area":
            supply = record
        area[direction] = _direction(record, supply)
    events = _events(history)
    used: set[str] = set()
    areas: list[dict[str, object]] = []
    for key in sorted(grouped):
        area = grouped[key]
        slug = _unique_slug(key, used)
        area["slug"] = slug
        area["url"] = f"{BASE}areas/{slug}.json"
        area["map_url"] = f"{SITE}#area={quote(key, safe='')}"
        area["history"] = [
            _history_item(event)
            for event in events
            if as_str(event.get("id")) and str(event.get("id")).startswith(f"{key}:")
        ]
        areas.append(area)
    return areas


def _blank(
    key: str,
    record: dict[str, object],
    payload: dict[str, object],
    year: object,
) -> dict[str, object]:
    return {
        "api_version": API_VERSION,
        "id": key,
        "slug": "",
        "url": "",
        "map_url": "",
        "area_type": record.get("area_type"),
        "area_id": record.get("area_id"),
        "area_name": record.get("area_name"),
        "operator": record.get("operator"),
        "municipality": record.get("municipality"),
        "province": record.get("province"),
        "lat": record.get("lat"),
        "lon": record.get("lon"),
        "supply_area_id": None,
        "year": year if isinstance(year, int) else None,
        "retrieved_at": record.get("retrieved_at") or payload.get("retrieved_at"),
        "offtake": None,
        "feed_in": None,
        "history": [],
        "license": record.get("license"),
        "license_url": record.get("license_url"),
        "attribution": payload.get("attribution"),
        "source_url": record.get("source_url"),
    }


def _direction(
    record: dict[str, object],
    supply: dict[str, object] | None,
) -> dict[str, object]:
    source = supply or {}
    return {
        "status": record.get("status"),
        "status_code": code if isinstance(code := record.get("status_code"), int) else None,
        "status_label_nl": record.get("status_label_nl"),
        "queue_mw": source.get("queue_mw"),
        "queue_requests": source.get("queue_requests"),
        "relief_year": source.get("expected_year_resolved")
        if isinstance(source.get("expected_year_resolved"), int)
        else None,
        "capacity_mw": source.get("capacity_mw"),
    }


def _index(retrieved: str | None, count: int) -> dict[str, object]:
    day = retrieved[:10] if retrieved and len(retrieved) >= 10 else None
    return {
        "api_version": API_VERSION,
        "title": "netcongestie-nl API",
        "snapshot_date": day,
        "retrieved_at": retrieved,
        "base_url": BASE,
        "area_count": count,
        "deep_link": f"{SITE}#area={{percent-encoded area id}}",
        "endpoints": {
            "index": "index.json",
            "meta": "meta.json",
            "postcodes": "postcodes.json",
            "changes": "changes.json",
            "schema": "schema.json",
            "area": "areas/{slug}.json",
        },
    }


def _meta(payload: dict[str, object], records: list[dict[str, object]]) -> dict[str, object]:
    retrieved = as_str(payload.get("retrieved_at"))
    operators = sorted({op for record in records if (op := as_str(record.get("operator")))})
    sources = payload.get("sources")
    cleaned: list[dict[str, object]] = []
    if isinstance(sources, list):
        for source in sources:
            if not isinstance(source, dict):
                continue
            cleaned.append(
                {
                    "id": source.get("id"),
                    "title": source.get("title"),
                    "source_url": source.get("source_url"),
                    "license": source.get("license"),
                    "license_url": source.get("license_url"),
                    "attribution": source.get("attribution"),
                }
            )
    return {
        "api_version": API_VERSION,
        "snapshot_date": retrieved[:10] if retrieved and len(retrieved) >= 10 else None,
        "retrieved_at": retrieved,
        "content_hash": payload.get("content_hash"),
        "demo": payload.get("demo") is True,
        "operators": operators,
        "attribution": payload.get("attribution"),
        "sources": cleaned,
    }


def _postcodes(areas: list[dict[str, object]]) -> dict[str, object]:
    index: dict[str, list[dict[str, object]]] = {}
    for area in areas:
        if area.get("area_type") != "postcode4":
            continue
        pc4 = as_str(area.get("area_id"))
        if pc4 is None:
            continue
        index.setdefault(pc4, []).append(
            {
                "id": area["id"],
                "slug": area["slug"],
                "operator": area["operator"],
                "url": area["url"],
            }
        )
    return {"api_version": API_VERSION, "postcodes": index}


def _changes(history: dict[str, object], areas: list[dict[str, object]]) -> dict[str, object]:
    by_id = {str(area["id"]): area for area in areas}
    rows: list[dict[str, object]] = []
    for event in _events(history):
        record_id = as_str(event.get("id"))
        if record_id is None or ":" not in record_id:
            continue
        area_key, direction = record_id.rsplit(":", 1)
        if direction not in {"offtake", "feed_in"}:
            continue
        area = by_id.get(area_key)
        rows.append(
            {
                "retrieved_at": event.get("retrieved_at"),
                "id": area_key,
                "slug": area.get("slug") if area else None,
                "record_id": record_id,
                "area_id": event.get("area_id"),
                "operator": event.get("operator"),
                "direction": direction,
                "before_status": event.get("before_status"),
                "after_status": event.get("after_status"),
                "before_code": event.get("before_code"),
                "after_code": event.get("after_code"),
                "url": area.get("url") if area else None,
                "map_url": f"{SITE}#area={quote(area_key, safe='')}",
            }
        )
    rows.sort(key=lambda item: str(item.get("retrieved_at") or ""), reverse=True)
    return {
        "api_version": API_VERSION,
        "since": history.get("since"),
        "month": history.get("month"),
        "note": history.get("note"),
        "truncated": len(rows) > _CHANGE_CAP,
        "changes": rows[:_CHANGE_CAP],
    }


def _events(history: dict[str, object]) -> list[dict[str, object]]:
    areas = history.get("areas")
    found: list[dict[str, object]] = []
    if not isinstance(areas, dict):
        return found
    for items in areas.values():
        if isinstance(items, list):
            found.extend(item for item in items if isinstance(item, dict))
    return found


def _history_item(event: dict[str, object]) -> dict[str, object]:
    return {
        "retrieved_at": event.get("retrieved_at"),
        "direction": event.get("direction"),
        "before_status": event.get("before_status"),
        "after_status": event.get("after_status"),
        "before_code": event.get("before_code"),
        "after_code": event.get("after_code"),
    }


def _unique_slug(value: str, used: set[str]) -> str:
    base = slugify(value)
    slug = base
    number = 2
    while slug in used:
        slug = f"{base}-{number}"
        number += 1
    used.add(slug)
    return slug


def _year_token(year: object) -> str:
    return str(year) if isinstance(year, int) else "na"
