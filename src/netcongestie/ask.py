"""Answer a capacity question from the published colours, with the limits in view."""

from __future__ import annotations

from netcongestie.lookup import search_records
from netcongestie.supply import link_supply_id, supply_ids, supply_stats
from netcongestie.textutil import as_number, as_str, classify_query

CAVEATS = (
    "Indicative only. This is not a confirmation of transport capacity "
    "and not an offer to connect.",
    "A PC6 is answered with the postcode4 rollup: the highest published PC6 colour, "
    "not one address.",
    "Queue and megawatt figures, when present, are for a supply area, not for the address.",
    "Check with the grid operator before a connection decision.",
)

_ROOM = {
    3: "no_room_indicated",
    2: "constrained",
    1: "limited",
    0: "colour_says_available",
    -1: "unknown",
}

_DIRECTION = {
    "offtake": "offtake",
    "afname": "offtake",
    "feed_in": "feed_in",
    "feed-in": "feed_in",
    "invoeding": "feed_in",
    "opwek": "feed_in",
}


def canonical_direction(value: str) -> str:
    key = value.strip().lower().replace(" ", "_")
    found = _DIRECTION.get(key)
    if found is None:
        raise ValueError("Direction must be offtake (afname) or feed_in (invoeding).")
    return found


def grid_room(
    records: list[dict[str, object]],
    postcode: str,
    mw: float,
    direction: str,
) -> dict[str, object]:
    if mw < 0:
        raise ValueError("Requested megawatts must be zero or greater.")
    canonical = canonical_direction(direction)
    kind, pc4 = classify_query(postcode)
    if kind == "text":
        raise ValueError(
            f"{postcode.strip()!r} is not a postcode. "
            "Use a PC4 such as 7471 or a PC6 such as 7471 AB."
        )
    matches = [
        record for record in search_records(records, pc4) if record.get("direction") == canonical
    ]
    ids = supply_ids(records)
    stats = supply_stats(records)
    answers: list[dict[str, object]] = []
    for record in matches:
        code = record.get("status_code")
        room = _ROOM.get(code, "unknown") if isinstance(code, int) else "unknown"
        linked = as_str(record.get("supply_area_id"))
        if linked not in ids:
            linked = link_supply_id(record.get("area_name"), ids)
        supply = stats.get((linked, canonical)) if linked is not None else None
        notes: list[str] = []
        capacity = as_number(supply.get("capacity_mw")) if supply else None
        if capacity is not None and mw > capacity:
            notes.append(
                f"The request ({_mw(mw)} MW) is larger than the published available "
                f"transport capacity of supply area {linked} ({_mw(capacity)} MW)."
            )
        answers.append(
            {
                "operator": record.get("operator"),
                "status": record.get("status"),
                "status_code": code if isinstance(code, int) else None,
                "room": room,
                "municipality": record.get("municipality"),
                "province": record.get("province"),
                "supply_area_id": linked,
                "capacity_mw": capacity,
                "queue_mw": supply.get("queue_mw") if supply else None,
                "queue_requests": supply.get("queue_requests") if supply else None,
                "relief_year": supply.get("expected_year_resolved") if supply else None,
                "notes": notes,
            }
        )
    summary = _summary(postcode.strip(), pc4, canonical, mw, answers)
    return {
        "postcode": " ".join(postcode.split()),
        "pc4": pc4,
        "requested_mw": mw,
        "direction": canonical,
        "room": _overall(answers),
        "answers": answers,
        "summary": summary,
        "caveats": list(CAVEATS),
    }


def format_answer(answer: dict[str, object]) -> str:
    lines = [str(answer.get("summary") or "")]
    caveats = answer.get("caveats")
    if isinstance(caveats, list):
        lines.append("")
        lines.extend(str(item) for item in caveats)
    return "\n".join(lines).strip()


def _summary(
    postcode: str,
    pc4: str,
    direction: str,
    mw: float,
    answers: list[dict[str, object]],
) -> str:
    lead = (
        f"Postcode {postcode} is postcode4 {pc4}. "
        f"Requested {_mw(mw)} MW {direction.replace('_', '-')}."
    )
    if not answers:
        return (
            f"{lead} Postcode4 {pc4} is not in this snapshot, so grid room is unknown. "
            "This is indicative, not a confirmation of transport capacity."
        )
    parts = []
    for item in answers:
        operator = item.get("operator")
        status = item.get("status") or "no colour"
        code = item.get("status_code")
        code_text = f" ({code})" if isinstance(code, int) else ""
        room = str(item.get("room") or "unknown").replace("_", " ")
        sentence = f"{operator}: {status}{code_text}, so the published colour reads as {room}."
        notes = item.get("notes")
        if isinstance(notes, list) and notes:
            sentence += " " + " ".join(str(note) for note in notes)
        parts.append(sentence)
    return (
        lead
        + " "
        + " ".join(parts)
        + " This is indicative, not a confirmation of transport capacity."
    )


def _overall(answers: list[dict[str, object]]) -> str:
    if not answers:
        return "unknown"
    rooms = [str(item.get("room")) for item in answers]
    order = (
        "no_room_indicated",
        "constrained",
        "limited",
        "unknown",
        "colour_says_available",
    )
    for room in order:
        if room in rooms:
            return room
    return "unknown"


def _mw(value: float) -> str:
    if value == int(value):
        return str(int(value))
    return str(value)
