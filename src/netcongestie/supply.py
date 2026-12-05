"""Join postcode areas to supply-area queue figures when the published names allow it.

``voedingsgebieden.csv`` publishes megawatts, queue size, request counts, and a
relief year per supply area. It does not publish a postcode. The postcode file
publishes a supply-area id on each PC6 row. Snapshots built after that field
was stored use it directly.

Older snapshots only kept the supply-area name. A link is made when that name
is the supply-area id, starts with ``"<id> - "``, or starts with an uppercase
code that is itself an id (``BL Beilen``). Place names that do not contain a
code are left unlinked. The queue is then omitted rather than guessed.
"""

from __future__ import annotations

from netcongestie.textutil import as_str


def supply_ids(records: list[dict[str, object]]) -> set[str]:
    found: set[str] = set()
    for record in records:
        if not str(record.get("id", "")).startswith("supply:"):
            continue
        area_id = as_str(record.get("area_id"))
        if area_id is not None:
            found.add(area_id)
    return found


def link_supply_id(area_name: object, ids: set[str]) -> str | None:
    """Return a supply-area id only for an unambiguous published code."""

    if not isinstance(area_name, str):
        return None
    name = area_name.strip()
    if name == "":
        return None
    if name in ids:
        return name
    if " - " in name:
        prefix = name.split(" - ", 1)[0].strip()
        if prefix in ids:
            return prefix
    token = name.split(" ", 1)[0].strip(" ,()")
    if (
        token in ids
        and token != name
        and len(token) >= 2
        and token.isupper()
        and any(char.isalpha() for char in token)
    ):
        return token
    return None


def supply_stats(records: list[dict[str, object]]) -> dict[tuple[str, str], dict[str, object]]:
    stats: dict[tuple[str, str], dict[str, object]] = {}
    for record in records:
        if not str(record.get("id", "")).startswith("supply:"):
            continue
        area_id = as_str(record.get("area_id"))
        direction = as_str(record.get("direction"))
        if area_id is None or direction is None:
            continue
        stats[(area_id, direction)] = record
    return stats


def attach_supply(
    points: list[dict[str, object]],
    records: list[dict[str, object]],
) -> None:
    """Add queue fields onto map points when a supply area is identified."""

    ids = supply_ids(records)
    stats = supply_stats(records)
    for point in points:
        stored = as_str(point.get("supply_area_id"))
        linked = stored if stored in ids else link_supply_id(point.get("name"), ids)
        if linked is None:
            continue
        point["supply_area_id"] = linked
        for direction in ("offtake", "feed_in"):
            row = stats.get((linked, direction))
            if row is None:
                continue
            _copy(point, row, "queue_mw", f"queue_mw_{direction}")
            _copy(point, row, "queue_requests", f"queue_requests_{direction}")
            _copy(point, row, "capacity_mw", f"capacity_mw_{direction}")
            _copy(point, row, "expected_year_resolved", f"relief_year_{direction}")


def supply_index(records: list[dict[str, object]]) -> dict[str, object]:
    """One row per supply area, with both directions side by side."""

    grouped: dict[str, dict[str, object]] = {}
    for record in records:
        if not str(record.get("id", "")).startswith("supply:"):
            continue
        area_id = as_str(record.get("area_id"))
        direction = as_str(record.get("direction"))
        if area_id is None or direction not in {"offtake", "feed_in"}:
            continue
        row = grouped.setdefault(
            area_id,
            {
                "id": area_id,
                "operator": record.get("operator"),
                "province": record.get("province"),
            },
        )
        assert direction is not None
        prefix = "offtake" if direction == "offtake" else "feed_in"
        for source, target in (
            ("queue_mw", f"queue_mw_{prefix}"),
            ("queue_requests", f"queue_requests_{prefix}"),
            ("capacity_mw", f"capacity_mw_{prefix}"),
            ("expected_year_resolved", f"relief_year_{prefix}"),
            ("required_mw", f"required_mw_{prefix}"),
        ):
            value = record.get(source)
            if value is not None:
                row[target] = value
    areas = [grouped[key] for key in sorted(grouped)]
    return {
        "note": (
            "Queue, request count, capacity, and relief year come from "
            "voedingsgebieden.csv. They are published per supply area, not per postcode. "
            "A blank cell in the source is omitted here."
        ),
        "areas": areas,
    }


def _copy(point: dict[str, object], row: dict[str, object], source: str, target: str) -> None:
    value = row.get(source)
    if value is not None:
        point[target] = value
