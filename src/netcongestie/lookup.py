"""Search snapshot records by postcode, place, operator, or supply area."""

from __future__ import annotations

from netcongestie.textutil import as_str, classify_query, fold

_HAYSTACK = (
    "id",
    "area_id",
    "area_name",
    "municipality",
    "province",
    "operator",
)


def search_records(records: list[dict[str, object]], query: str) -> list[dict[str, object]]:
    kind, key = classify_query(query)
    if kind in {"pc4", "pc6"}:
        hits = [
            record
            for record in records
            if record.get("area_type") == "postcode4" and record.get("area_id") == key
        ]
    else:
        if key == "":
            raise ValueError("Give a postcode or a place name. Example: netcongestie lookup 7471")
        hits = [record for record in records if key in _haystack(record)]
    hits.sort(key=lambda record: str(record.get("id") or ""))
    return hits


def lookup_note(query: str) -> str | None:
    kind, key = classify_query(query)
    if kind != "pc6":
        return None
    shown = " ".join(query.split())
    return (
        f"{shown} is postcode4 {key}. The colour is the highest PC6 colour in that "
        "postcode4, not a measurement of one address."
    )


def format_lookup(query: str, matches: list[dict[str, object]]) -> str:
    lines: list[str] = []
    note = lookup_note(query)
    if note is not None:
        lines.append(note)
    if not matches:
        lines.append(f"No areas match {query.strip()!r}.")
        return "\n".join(lines)
    shown = matches[:40]
    lines.extend(_format_record(record) for record in shown)
    extra = len(matches) - len(shown)
    if extra > 0:
        lines.append(f"{extra} more matches. Narrow the query.")
    return "\n".join(lines)


def _haystack(record: dict[str, object]) -> str:
    parts = [as_str(record.get(field)) or "" for field in _HAYSTACK]
    return fold(" ".join(parts))


def _format_record(record: dict[str, object]) -> str:
    status = as_str(record.get("status")) or "no colour"
    code = record.get("status_code")
    code_text = f" ({code})" if isinstance(code, int) else ""
    place = ", ".join(
        part
        for part in (as_str(record.get("municipality")), as_str(record.get("province")))
        if part is not None
    )
    bits = [
        as_str(record.get("area_id")) or as_str(record.get("id")) or "",
        as_str(record.get("operator")) or "",
        as_str(record.get("direction")) or "",
        f"{status}{code_text}",
    ]
    if place:
        bits.append(place)
    name = as_str(record.get("area_name"))
    if name is not None:
        bits.append(name)
    return "  ".join(bits)
