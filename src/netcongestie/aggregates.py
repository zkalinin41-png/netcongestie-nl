"""Municipality and province grades from postcode4 offtake colours.

The grade is a summary invented by this project so a table can be sorted.
It is not a score from a grid operator or from the ACM.
"""

from __future__ import annotations

from netcongestie.textutil import as_str

GRADE_METHOD = (
    "This grade is not an official score. For each postcode4 and operator, "
    "the offtake colour is weighted transparent 0, yellow 1, orange 2, red 3. "
    "No-information rows are left out. The mean of those weights is graded "
    "A below 0.50, B below 1.25, C below 1.75, D below 2.25, E below 2.75, "
    "and F from 2.75. A province mean is taken over its postcode areas, "
    "not over its municipalities, so a small municipality does not count "
    "as much as a large one."
)

_WEIGHT = {"transparent": 0, "yellow": 1, "orange": 2, "red": 3}


def grade_for(mean: float) -> str:
    if mean < 0.50:
        return "A"
    if mean < 1.25:
        return "B"
    if mean < 1.75:
        return "C"
    if mean < 2.25:
        return "D"
    if mean < 2.75:
        return "E"
    return "F"


def build_aggregates(records: list[dict[str, object]]) -> dict[str, object]:
    municipalities: dict[tuple[str, str], list[str]] = {}
    provinces: dict[str, list[str]] = {}
    for record in records:
        if record.get("area_type") != "postcode4" or record.get("direction") != "offtake":
            continue
        status = as_str(record.get("status")) or "no_information"
        municipality = as_str(record.get("municipality")) or "(no municipality)"
        province = as_str(record.get("province")) or "(no province)"
        municipalities.setdefault((municipality, province), []).append(status)
        provinces.setdefault(province, []).append(status)
    return {
        "method": GRADE_METHOD,
        "direction_graded": "offtake",
        "municipalities": [
            _row(name, statuses, province=province)
            for (name, province), statuses in sorted(municipalities.items())
        ],
        "provinces": [
            _row(name, statuses, province=None) for name, statuses in sorted(provinces.items())
        ],
    }


def _row(name: str, statuses: list[str], *, province: str | None) -> dict[str, object]:
    counts = {key: 0 for key in ("transparent", "yellow", "orange", "red", "no_information")}
    for status in statuses:
        if status not in counts:
            counts["no_information"] += 1
        else:
            counts[status] += 1
    scored = [status for status in statuses if status in _WEIGHT]
    mean: float | None
    grade: str | None
    if not scored:
        mean = None
        grade = None
    else:
        mean = round(sum(_WEIGHT[status] for status in scored) / len(scored), 2)
        grade = grade_for(mean)
    row: dict[str, object] = {
        "name": name,
        "areas": len(statuses),
        "scored": len(scored),
        "mean": mean,
        "grade": grade,
        "counts": counts,
    }
    if province is not None:
        row["province"] = province
    return row
