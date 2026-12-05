"""Screen a CSV of postcodes into one report row per operator."""

from __future__ import annotations

import csv
import io
from collections.abc import Callable

from netcongestie.aggregates import grade_for
from netcongestie.errors import DataError
from netcongestie.fetchers.http import FetchError
from netcongestie.lookup import search_records
from netcongestie.supply import link_supply_id, supply_ids, supply_stats
from netcongestie.textutil import as_str, classify_query, fold

_WEIGHT = {"transparent": 0.0, "yellow": 1.0, "orange": 2.0, "red": 3.0}
_INPUT_COLUMNS = ("postcode", "pc6", "pc4", "address", "query", "postcode4")
_OUTPUT = (
    "input",
    "pc4",
    "operator",
    "municipality",
    "province",
    "offtake_status",
    "offtake_code",
    "feed_in_status",
    "feed_in_code",
    "grade",
    "supply_area_id",
    "queue_mw_offtake",
    "queue_requests_offtake",
    "relief_year_offtake",
    "capacity_mw_offtake",
    "note",
)


def screen_csv(
    text: str,
    records: list[dict[str, object]],
    *,
    geocoder: Callable[[str], str] | None = None,
) -> str:
    rows = _read_rows(text)
    column = _input_column(rows)
    ids = supply_ids(records)
    stats = supply_stats(records)
    written: list[dict[str, str]] = []
    for raw in rows:
        cell = (raw.get(column) or "").strip()
        if cell == "":
            written.append(_blank("empty row"))
            continue
        written.extend(_screen_cell(cell, records, ids, stats, geocoder))
    return _render(written)


def _screen_cell(
    cell: str,
    records: list[dict[str, object]],
    ids: set[str],
    stats: dict[tuple[str, str], dict[str, object]],
    geocoder: Callable[[str], str] | None,
) -> list[dict[str, str]]:
    kind, key = classify_query(cell)
    note = ""
    if kind == "text":
        if geocoder is not None:
            try:
                resolved = geocoder(cell)
            except (FetchError, DataError, ValueError, OSError) as exc:
                return [_blank(f"Address search failed: {exc}", cell)]
            kind, key = classify_query(resolved)
            note = f"Resolved with PDOK Locatieserver to {resolved}."
        else:
            matches = search_records(records, cell)
            postcodes = {
                area
                for record in matches
                if record.get("area_type") == "postcode4"
                and (area := as_str(record.get("area_id")))
            }
            if not postcodes:
                return [
                    _blank(
                        "No local match. Re-run with --geocode to ask PDOK Locatieserver.",
                        cell,
                    )
                ]
            if len(postcodes) > 15:
                return [_blank("Too many matches. Use a postcode.", cell)]
            rows: list[dict[str, str]] = []
            for pc4 in sorted(postcodes):
                rows.extend(_rows_for_pc4(cell, pc4, records, ids, stats, note))
            return rows
    return _rows_for_pc4(cell, key, records, ids, stats, note)


def _rows_for_pc4(
    cell: str,
    pc4: str,
    records: list[dict[str, object]],
    ids: set[str],
    stats: dict[tuple[str, str], dict[str, object]],
    note: str,
) -> list[dict[str, str]]:
    matches = [record for record in search_records(records, pc4)]
    if not matches:
        return [_blank(f"Postcode4 {pc4} is not in this snapshot.", cell, pc4)]
    by_operator: dict[str, dict[str, dict[str, object]]] = {}
    for record in matches:
        operator = as_str(record.get("operator")) or ""
        direction = as_str(record.get("direction")) or ""
        by_operator.setdefault(operator, {})[direction] = record
    rows: list[dict[str, str]] = []
    rollup = ""
    if classify_query(cell)[0] == "pc6":
        rollup = "PC6 uses the postcode4 rollup, not one address."
    for operator, directions in sorted(by_operator.items()):
        offtake = directions.get("offtake", {})
        feed_in = directions.get("feed_in", {})
        base = offtake or feed_in
        linked = as_str(base.get("supply_area_id"))
        if linked not in ids:
            linked = link_supply_id(base.get("area_name"), ids)
        supply = stats.get((linked, "offtake")) if linked else None
        status = as_str(offtake.get("status"))
        grade = grade_for(_WEIGHT[status]) if status in _WEIGHT else ""
        extra = " ".join(part for part in (note, rollup) if part)
        rows.append(
            {
                "input": cell,
                "pc4": pc4,
                "operator": operator,
                "municipality": as_str(base.get("municipality")) or "",
                "province": as_str(base.get("province")) or "",
                "offtake_status": status or "",
                "offtake_code": _code(offtake.get("status_code")),
                "feed_in_status": as_str(feed_in.get("status")) or "",
                "feed_in_code": _code(feed_in.get("status_code")),
                "grade": grade,
                "supply_area_id": linked or "",
                "queue_mw_offtake": _num(supply, "queue_mw"),
                "queue_requests_offtake": _num(supply, "queue_requests"),
                "relief_year_offtake": _num(supply, "expected_year_resolved"),
                "capacity_mw_offtake": _num(supply, "capacity_mw"),
                "note": extra,
            }
        )
    return rows


def _read_rows(text: str) -> list[dict[str, str]]:
    if not text.strip():
        raise ValueError("The screening file is empty.")
    header_line = text.splitlines()[0]
    delimiter = ";" if header_line.count(";") > header_line.count(",") else ","
    try:
        reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
        fieldnames = reader.fieldnames
        rows = [{str(key): (value or "") for key, value in row.items()} for row in reader]
    except csv.Error as exc:
        raise ValueError(f"The screening file is not valid CSV: {exc}.") from exc
    if not fieldnames:
        raise ValueError("The screening file has no header row.")
    if not rows:
        raise ValueError("The screening file has a header but no rows.")
    return rows


def _input_column(rows: list[dict[str, str]]) -> str:
    names = {fold(name): name for name in rows[0]}
    for candidate in _INPUT_COLUMNS:
        found = names.get(candidate)
        if found is not None:
            return found
    joined = ", ".join(_INPUT_COLUMNS)
    raise ValueError(f"The screening file needs a column named one of: {joined}.")


def _render(rows: list[dict[str, str]]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=_OUTPUT, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def _blank(note: str, cell: str = "", pc4: str = "") -> dict[str, str]:
    row = {column: "" for column in _OUTPUT}
    row["input"] = cell
    row["pc4"] = pc4
    row["note"] = note
    return row


def _code(value: object) -> str:
    return str(value) if isinstance(value, int) else ""


def _num(row: dict[str, object] | None, key: str) -> str:
    if row is None:
        return ""
    value = row.get(key)
    if value is None:
        return ""
    return str(value)
