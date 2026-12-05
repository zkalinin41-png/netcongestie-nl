"""Per-area colour history read from data/changes.jsonl."""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path

from netcongestie.errors import DataError
from netcongestie.lookup import search_records
from netcongestie.resources import load_json_text
from netcongestie.store import data_dir
from netcongestie.textutil import as_str, classify_query


def empty_history(since: str | None, *, today: date | None = None) -> dict[str, object]:
    day = today or datetime.now(UTC).date()
    return {
        "since": since,
        "month": day.strftime("%Y-%m"),
        "month_changes": [],
        "areas": {},
        "note": "No colour changes recorded.",
    }


def read_change_lines(root: Path) -> list[dict[str, object]]:
    path = data_dir(root) / "changes.jsonl"
    if not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise DataError("changes.jsonl is not valid UTF-8.") from exc
    lines: list[dict[str, object]] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip():
            continue
        payload = load_json_text(raw, source=f"changes.jsonl line {number}")
        if not isinstance(payload, dict):
            raise DataError(f"changes.jsonl line {number} is not a JSON object.")
        lines.append({str(key): value for key, value in payload.items()})
    return lines


def build_history(root: Path, *, today: date | None = None) -> dict[str, object]:
    return index_lines(read_change_lines(root), today=today)


def index_lines(
    lines: list[dict[str, object]],
    *,
    today: date | None = None,
) -> dict[str, object]:
    day = today or datetime.now(UTC).date()
    month = day.strftime("%Y-%m")
    since: str | None = None
    areas: dict[str, list[dict[str, object]]] = {}
    month_changes: list[dict[str, object]] = []
    for line in lines:
        if since is None:
            since = as_str(line.get("retrieved_at"))
        retrieved = as_str(line.get("retrieved_at"))
        for event in _events(line):
            item = dict(event)
            item["retrieved_at"] = retrieved
            area_id = as_str(item.get("id"))
            if area_id is None:
                continue
            areas.setdefault(area_id, []).append(item)
            if retrieved is not None and retrieved.startswith(month):
                month_changes.append(item)
    count = sum(len(events) for events in areas.values())
    note = "No colour changes recorded." if count == 0 else f"{count} colour changes recorded."
    return {
        "since": since,
        "month": month,
        "month_changes": month_changes,
        "areas": areas,
        "note": note,
    }


def history_for(
    document: dict[str, object],
    records: list[dict[str, object]],
    query: str,
) -> dict[str, object]:
    matches = search_records(records, query)
    ids = {record_id for record in matches if (record_id := as_str(record.get("id"))) is not None}
    kind, key = classify_query(query)
    areas = document.get("areas")
    events: list[dict[str, object]] = []
    if isinstance(areas, dict):
        for area_id, items in areas.items():
            if not isinstance(area_id, str) or not isinstance(items, list):
                continue
            in_query = area_id in ids or (kind in {"pc4", "pc6"} and f":{key}:" in area_id)
            if not in_query:
                continue
            events.extend(item for item in items if isinstance(item, dict))
    return {
        "query": query,
        "since": document.get("since"),
        "matches": [as_str(record.get("id")) for record in matches],
        "events": events,
    }


def format_history(result: dict[str, object]) -> str:
    matches = result.get("matches")
    events = result.get("events")
    match_ids = (
        [item for item in matches if isinstance(item, str)] if isinstance(matches, list) else []
    )
    event_rows = (
        [item for item in events if isinstance(item, dict)] if isinstance(events, list) else []
    )
    if not match_ids and not event_rows:
        return f"No areas match {str(result.get('query') or '').strip()!r}."
    since = as_str(result.get("since")) or "the first snapshot"
    lines = [f"Colour history since {since}."]
    by_id: dict[str, list[dict[str, object]]] = {}
    for event in event_rows:
        area_id = as_str(event.get("id"))
        if area_id is not None:
            by_id.setdefault(area_id, []).append(event)
    ordered = match_ids or sorted(by_id)
    seen: set[str] = set()
    for area_id in ordered:
        if area_id in seen:
            continue
        seen.add(area_id)
        rows = by_id.get(area_id, [])
        lines.append(area_id)
        if not rows:
            lines.append("  No colour change recorded.")
            continue
        for event in rows:
            lines.append("  " + _event_line(event))
    return "\n".join(lines)


def _events(line: dict[str, object]) -> list[dict[str, object]]:
    raw = line.get("colour_changes")
    if isinstance(raw, list):
        return [item for item in raw if isinstance(item, dict)]
    sample = line.get("sample")
    if not isinstance(sample, list):
        return []
    grouped: dict[str, dict[str, object]] = {}
    for item in sample:
        if not isinstance(item, dict):
            continue
        area_id = as_str(item.get("id"))
        field = as_str(item.get("field"))
        if area_id is None or field not in {"status", "status_code"}:
            continue
        row = grouped.setdefault(area_id, {"id": area_id})
        if field == "status":
            row["before_status"] = item.get("before")
            row["after_status"] = item.get("after")
        else:
            row["before_code"] = item.get("before")
            row["after_code"] = item.get("after")
    return list(grouped.values())


def _event_line(event: dict[str, object]) -> str:
    when = as_str(event.get("retrieved_at")) or "unknown time"
    before = _status_text(event.get("before_status"), event.get("before_code"))
    after = _status_text(event.get("after_status"), event.get("after_code"))
    return f"{when}  {before} -> {after}"


def _status_text(status: object, code: object) -> str:
    if status is None and code is None:
        return "none"
    label = status if isinstance(status, str) else "unknown"
    if isinstance(code, int):
        return f"{label} ({code})"
    return str(label)
