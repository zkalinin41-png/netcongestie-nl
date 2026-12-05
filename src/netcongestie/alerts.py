"""Atom and JSON feeds for colour changes. No account and no paid service."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from netcongestie.textutil import as_str, slugify

SITE = "https://zkalinin41-png.github.io/netcongestie-nl/"
_ATOM = "http://www.w3.org/2005/Atom"
_FEED_CAP = 500


def flatten_changes(document: dict[str, object]) -> list[dict[str, object]]:
    areas = document.get("areas")
    events: list[dict[str, object]] = []
    if not isinstance(areas, dict):
        return events
    for items in areas.values():
        if isinstance(items, list):
            events.extend(item for item in items if isinstance(item, dict))
    events.sort(key=lambda item: str(item.get("retrieved_at") or ""), reverse=True)
    return events


def atom_feed(document: dict[str, object], *, self_url: str | None = None) -> str:
    ET.register_namespace("", _ATOM)
    events = flatten_changes(document)[:_FEED_CAP]
    updated = as_str(document.get("since")) or "1970-01-01T00:00:00Z"
    if events:
        stamp = as_str(events[0].get("retrieved_at"))
        if stamp is not None:
            updated = stamp
    href = self_url or f"{SITE}alerts.xml"
    feed = ET.Element(f"{{{_ATOM}}}feed")
    _text(feed, "title", "Netcongestie NL colour changes")
    _text(feed, "id", href)
    _text(feed, "updated", updated)
    subtitle = str(document.get("note") or "Colour changes between published snapshots.")
    total = len(flatten_changes(document))
    if total > _FEED_CAP:
        subtitle = f"{subtitle} This feed lists the newest {_FEED_CAP} of {total}."
    _text(feed, "subtitle", subtitle)
    _link(feed, href, rel="self")
    _link(feed, SITE, rel="alternate")
    for event in events:
        feed.append(_entry(event))
    body = ET.tostring(feed, encoding="unicode", xml_declaration=False)
    return '<?xml version="1.0" encoding="utf-8"?>\n' + body + "\n"


def json_feed(
    document: dict[str, object],
    *,
    title: str,
    feed_url: str,
    events: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    rows = flatten_changes(document) if events is None else events
    return {
        "version": "https://jsonfeed.org/version/1.1",
        "title": title,
        "home_page_url": SITE,
        "feed_url": feed_url,
        "description": document.get("note"),
        "items": [_item(event) for event in rows[:_FEED_CAP]],
    }


def postcode_feed(
    pc4: str,
    records: list[dict[str, object]],
    events: list[dict[str, object]],
    *,
    retrieved_at: str | None,
) -> dict[str, object]:
    """Current colours plus later changes. Item ids change when a colour changes."""

    items: list[dict[str, object]] = []
    for record in records:
        if record.get("direction") not in {"offtake", "feed_in"}:
            continue
        code = record.get("status_code")
        record_id = as_str(record.get("id")) or pc4
        items.append(
            {
                "id": f"status:{record_id}:{code}",
                "title": _record_title(record),
                "content_text": _record_title(record),
                "url": f"{SITE}?q={pc4}",
                "date_published": retrieved_at,
            }
        )
    for event in events:
        items.append(_item(event))
    return {
        "version": "https://jsonfeed.org/version/1.1",
        "title": f"Netcongestie NL {pc4}",
        "home_page_url": f"{SITE}?q={pc4}",
        "feed_url": f"{SITE}api/feeds/postcodes/{pc4}.json",
        "description": (
            "Current postcode4 colours and any recorded colour changes. "
            "A PC6 in this postcode uses the same rollup."
        ),
        "items": items,
    }


def write_feeds(
    output: Path,
    records: list[dict[str, object]],
    document: dict[str, object],
    *,
    retrieved_at: str | None,
) -> None:
    from netcongestie.resources import dump_json

    events = flatten_changes(document)
    (output / "alerts.xml").write_text(atom_feed(document), encoding="utf-8")
    dump_json(
        output / "api" / "alerts.json",
        json_feed(
            document,
            title="Netcongestie NL colour changes",
            feed_url=f"{SITE}api/alerts.json",
        ),
    )
    operator_dir = output / "api" / "feeds" / "operators"
    postcode_dir = output / "api" / "feeds" / "postcodes"
    operator_dir.mkdir(parents=True, exist_ok=True)
    postcode_dir.mkdir(parents=True, exist_ok=True)

    by_operator: dict[str, list[dict[str, object]]] = {}
    for event in events:
        operator = as_str(event.get("operator")) or "unknown"
        by_operator.setdefault(operator, []).append(event)
    operators = sorted({as_str(record.get("operator")) or "" for record in records} - {""})
    index_ops: dict[str, str] = {}
    for operator in operators:
        slug = slugify(operator)
        relative = f"operators/{slug}.json"
        index_ops[operator] = relative
        dump_json(
            operator_dir / f"{slug}.json",
            json_feed(
                document,
                title=f"Netcongestie NL {operator}",
                feed_url=f"{SITE}api/feeds/{relative}",
                events=by_operator.get(operator, []),
            ),
        )

    by_pc4: dict[str, list[dict[str, object]]] = {}
    pc4_events: dict[str, list[dict[str, object]]] = {}
    for record in records:
        if record.get("area_type") != "postcode4":
            continue
        pc4 = as_str(record.get("area_id"))
        if pc4 is not None:
            by_pc4.setdefault(pc4, []).append(record)
    for event in events:
        pc4 = as_str(event.get("area_id"))
        if pc4 is not None:
            pc4_events.setdefault(pc4, []).append(event)
    for pc4, group in by_pc4.items():
        dump_json(
            postcode_dir / f"{pc4}.json",
            postcode_feed(pc4, group, pc4_events.get(pc4, []), retrieved_at=retrieved_at),
        )
    dump_json(
        output / "api" / "feeds" / "index.json",
        {
            "atom": f"{SITE}alerts.xml",
            "json": f"{SITE}api/alerts.json",
            "operators": index_ops,
            "postcode_pattern": "postcodes/{pc4}.json",
            "note": (
                "Operator feeds list colour changes. "
                "A postcode feed lists the current colour and any recorded changes. "
                "GitHub issue alerts and an optional webhook run from the daily workflow "
                "when a colour changes. Set the repository variable ALERT_WEBHOOK_URL "
                "to POST the same JSON. No secret is stored in the repository."
            ),
        },
    )


def _entry(event: dict[str, object]) -> ET.Element:
    entry = ET.Element(f"{{{_ATOM}}}entry")
    when = as_str(event.get("retrieved_at")) or "1970-01-01T00:00:00Z"
    area = as_str(event.get("area_id")) or as_str(event.get("id")) or "area"
    code = event.get("after_code")
    _text(entry, "title", _event_title(event))
    _text(entry, "id", f"urn:netcongestie:{when}:{event.get('id')}:{code}")
    _text(entry, "updated", when)
    _link(entry, f"{SITE}?q={area}")
    _text(entry, "summary", _event_title(event))
    return entry


def _item(event: dict[str, object]) -> dict[str, object]:
    when = as_str(event.get("retrieved_at")) or ""
    area = as_str(event.get("area_id")) or ""
    title = _event_title(event)
    return {
        "id": f"urn:netcongestie:{when}:{event.get('id')}:{event.get('after_code')}",
        "url": f"{SITE}?q={area}",
        "title": title,
        "content_text": title,
        "date_published": when or None,
    }


def _event_title(event: dict[str, object]) -> str:
    area = as_str(event.get("area_id")) or as_str(event.get("id")) or "area"
    operator = as_str(event.get("operator")) or ""
    direction = as_str(event.get("direction")) or ""
    before = _label(event.get("before_status"), event.get("before_code"))
    after = _label(event.get("after_status"), event.get("after_code"))
    return f"{area} {operator} {direction}: {before} -> {after}".strip()


def _record_title(record: dict[str, object]) -> str:
    return (
        f"{record.get('area_id')} {record.get('operator')} {record.get('direction')}: "
        f"{record.get('status') or 'no colour'}"
    )


def _label(status: object, code: object) -> str:
    if status is None and code is None:
        return "none"
    text = status if isinstance(status, str) else "unknown"
    if isinstance(code, int):
        return f"{text} ({code})"
    return str(text)


def _text(parent: ET.Element, tag: str, value: str) -> None:
    node = ET.SubElement(parent, f"{{{_ATOM}}}{tag}")
    node.text = value


def _link(parent: ET.Element, href: str, *, rel: str = "alternate") -> None:
    ET.SubElement(parent, f"{{{_ATOM}}}link", {"href": href, "rel": rel})
