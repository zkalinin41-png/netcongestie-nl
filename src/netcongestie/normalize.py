"""Turn source rows into one record schema."""

from __future__ import annotations

from collections import Counter

from netcongestie.fetchers.capaciteitskaart import (
    AREA_URL,
    ATTRIBUTION,
    LICENSE,
    LICENSE_URL,
    PC6_URL,
    TITLE,
)
from netcongestie.fetchers.pdok_pc4 import ATTRIBUTION as GEO_ATTRIBUTION
from netcongestie.fetchers.pdok_pc4 import COLLECTION_URL
from netcongestie.fetchers.pdok_pc4 import LICENSE as GEO_LICENSE
from netcongestie.fetchers.pdok_pc4 import LICENSE_URL as GEO_LICENSE_URL
from netcongestie.fetchers.pdok_pc4 import SOURCE_ID as GEO_SOURCE_ID
from netcongestie.fetchers.pdok_pc4 import TITLE as GEO_TITLE
from netcongestie.models import (
    DIRECTION_NL,
    SCHEMA_VERSION,
    STATUS_BY_CODE,
    Dataset,
    FetchResult,
    Postcode6Row,
    Record,
    SourceInfo,
    SupplyAreaRow,
)

_INDICATIVE = (
    "Indicative snapshot. Not a formal confirmation of available transport capacity. "
    "Check with the grid operator before a connection decision."
)


def build_dataset(
    capacity: FetchResult,
    geometry: FetchResult,
    *,
    retrieved_at: str,
    demo: bool,
    demo_note: str | None,
) -> Dataset:
    centroids = geometry.centroids or {}
    warnings = list(capacity.warnings) + list(geometry.warnings)
    records: list[Record] = []
    coded = tuple(row for row in capacity.postcodes if row.postcode)
    uncoded = tuple(row for row in capacity.postcodes if not row.postcode)
    records.extend(_postcode_records(coded, centroids, retrieved_at, warnings))
    records.extend(_uncoded_records(uncoded, retrieved_at, warnings))
    records.extend(_supply_records(capacity.supply_areas, retrieved_at))
    records.sort(key=lambda record: record.id)
    geometry_stamp = geometry.centroid_retrieved_at or retrieved_at
    sources = (
        SourceInfo(
            id="capaciteitskaart_pc6",
            title=TITLE,
            source_url=PC6_URL,
            license=LICENSE,
            license_url=LICENSE_URL,
            attribution=ATTRIBUTION,
            retrieved_at=retrieved_at,
            description=(
                "Postcode colour codes (afname and opwek) from congestie_pc6.csv. "
                "Aggregated here to postcode4 by operator: the status is the highest "
                "published colour code among the PC6 rows, ignoring -1 when any other "
                "code is present. " + _INDICATIVE
            ),
        ),
        SourceInfo(
            id="capaciteitskaart_supply_areas",
            title=TITLE,
            source_url=AREA_URL,
            license=LICENSE,
            license_url=LICENSE_URL,
            attribution=ATTRIBUTION,
            retrieved_at=retrieved_at,
            description=(
                "Supply-area (voedingsgebied) megawatts and queues from voedingsgebieden.csv. "
                "That file does not publish a colour code, so status_code is null. " + _INDICATIVE
            ),
        ),
        SourceInfo(
            id=GEO_SOURCE_ID,
            title=GEO_TITLE,
            source_url=COLLECTION_URL,
            license=GEO_LICENSE,
            license_url=GEO_LICENSE_URL,
            attribution=GEO_ATTRIBUTION,
            retrieved_at=geometry_stamp,
            description=(
                "Map anchors only. Centroid of the CBS postcode4 polygon for 2024. "
                "Not a congestion measurement and not a substation coordinate."
            ),
        ),
    )
    return Dataset(
        schema_version=SCHEMA_VERSION,
        retrieved_at=retrieved_at,
        demo=demo,
        demo_note=demo_note,
        indicative=True,
        attribution=ATTRIBUTION,
        sources=sources,
        warnings=tuple(warnings),
        records=tuple(records),
    )


def _postcode_records(
    rows: tuple[Postcode6Row, ...],
    centroids: dict[str, tuple[float, float]],
    retrieved_at: str,
    warnings: list[str],
) -> list[Record]:
    names: dict[tuple[str, str], Counter[str]] = {}
    supply_ids: dict[tuple[str, str], Counter[str]] = {}
    municipalities: dict[tuple[str, str], Counter[str]] = {}
    provinces: dict[tuple[str, str], Counter[str]] = {}
    codes: dict[tuple[str, str, str], Counter[int]] = {}
    for row in rows:
        pc4 = row.postcode[:4]
        group = (pc4, row.operator)
        names.setdefault(group, Counter())[row.supply_area_name] += 1
        if row.supply_area_id:
            supply_ids.setdefault(group, Counter())[row.supply_area_id] += 1
        municipalities.setdefault(group, Counter())[row.municipality] += 1
        provinces.setdefault(group, Counter())[row.province] += 1
        codes.setdefault((*group, "offtake"), Counter())[row.afname] += 1
        codes.setdefault((*group, "feed_in"), Counter())[row.opwek] += 1

    missing: list[str] = []
    records: list[Record] = []
    for (pc4, operator, direction), counter in codes.items():
        status_code = _worst(counter)
        status, label = STATUS_BY_CODE[status_code]
        point = centroids.get(pc4)
        if point is None and pc4 not in missing:
            missing.append(pc4)
        lon = point[0] if point is not None else None
        lat = point[1] if point is not None else None
        records.append(
            Record(
                id=f"pc4:{pc4}:{operator}:{direction}",
                area_type="postcode4",
                area_id=pc4,
                area_name=_mode(names[(pc4, operator)]),
                operator=operator,
                direction=direction,
                direction_nl=DIRECTION_NL[direction],
                status_code=status_code,
                status=status,
                status_label_nl=label,
                source="capaciteitskaart",
                retrieved_at=retrieved_at,
                source_url=PC6_URL,
                license=LICENSE,
                license_url=LICENSE_URL,
                pc6_count=sum(counter.values()),
                status_counts={str(code): count for code, count in sorted(counter.items())},
                municipality=_mode(municipalities[(pc4, operator)]),
                province=_mode(provinces[(pc4, operator)]),
                supply_area_id=_mode(supply_ids.get((pc4, operator), Counter())),
                lat=lat,
                lon=lon,
                geometry_source=GEO_SOURCE_ID if lat is not None else None,
                geometry_source_url=COLLECTION_URL if lat is not None else None,
                geometry_license=GEO_LICENSE if lat is not None else None,
                geometry_attribution=GEO_ATTRIBUTION if lat is not None else None,
            )
        )
    if missing:
        sample = ", ".join(sorted(missing)[:8])
        warnings.append(
            f"{len(missing)} postcode4 values have no CBS/PDOK centroid (for example {sample})."
        )
    return records


def _uncoded_records(
    rows: tuple[Postcode6Row, ...],
    retrieved_at: str,
    warnings: list[str],
) -> list[Record]:
    """Rows in congestie_pc6.csv that name a supply area but no postcode.

    The 2026-12-04 file has 36 of these, all Stedin, colour -1. They are kept
    so the empty postcode is visible instead of dropped.
    """

    if not rows:
        return []
    codes: dict[tuple[str, str, str], Counter[int]] = {}
    names: dict[tuple[str, str], Counter[str]] = {}
    for row in rows:
        group = (row.supply_area_id, row.operator)
        names.setdefault(group, Counter())[row.supply_area_name] += 1
        codes.setdefault((*group, "offtake"), Counter())[row.afname] += 1
        codes.setdefault((*group, "feed_in"), Counter())[row.opwek] += 1
    warnings.append(
        f"{len(rows)} postcode rows have an empty postcode and are kept by supply-area id."
    )
    records: list[Record] = []
    for (area_id, operator, direction), counter in codes.items():
        status_code = _worst(counter)
        status, label = STATUS_BY_CODE[status_code]
        records.append(
            Record(
                id=f"pc6-nogeocode:{area_id}:{operator}:{direction}",
                area_type="supply_area",
                area_id=area_id,
                area_name=_mode(names[(area_id, operator)]) or area_id,
                operator=operator,
                direction=direction,
                direction_nl=DIRECTION_NL[direction],
                status_code=status_code,
                status=status,
                status_label_nl=label,
                source="capaciteitskaart",
                retrieved_at=retrieved_at,
                source_url=PC6_URL,
                license=LICENSE,
                license_url=LICENSE_URL,
                pc6_count=sum(counter.values()),
                status_counts={str(code): count for code, count in sorted(counter.items())},
                note="congestie_pc6.csv row with an empty postcode",
            )
        )
    return records


def _supply_records(rows: tuple[SupplyAreaRow, ...], retrieved_at: str) -> list[Record]:
    records: list[Record] = []
    for row in rows:
        year = "na" if row.year is None else str(row.year)
        pairs = (
            (
                "offtake",
                row.capacity_offtake,
                row.required_offtake,
                row.queue_offtake,
                row.requests_offtake,
                row.forecast_offtake,
                row.resolved_offtake,
            ),
            (
                "feed_in",
                row.capacity_feed_in,
                row.required_feed_in,
                row.queue_feed_in,
                row.requests_feed_in,
                row.forecast_feed_in,
                row.resolved_feed_in,
            ),
        )
        for direction, capacity, required, queue, requests, forecast, resolved in pairs:
            records.append(
                Record(
                    id=f"supply:{row.area_id}:{year}:{direction}",
                    area_type="supply_area",
                    area_id=row.area_id,
                    area_name=row.area_id,
                    operator=row.operator,
                    direction=direction,
                    direction_nl=DIRECTION_NL[direction],
                    status_code=None,
                    status=None,
                    status_label_nl=None,
                    source="capaciteitskaart",
                    retrieved_at=retrieved_at,
                    source_url=AREA_URL,
                    license=LICENSE,
                    license_url=LICENSE_URL,
                    province=row.province or None,
                    year=row.year,
                    capacity_mw=capacity,
                    required_mw=required,
                    queue_mw=queue,
                    queue_requests=requests,
                    forecast_mw=forecast,
                    expected_year_resolved=resolved,
                    period_start=row.period_start,
                    period_end=row.period_end,
                    quarter=row.quarter,
                    detail_url=row.detail_url,
                    note=row.info,
                )
            )
    return records


def _worst(counter: Counter[int]) -> int:
    known = [code for code in counter if code != -1]
    if known:
        return max(known)
    return -1


def _mode(counter: Counter[str]) -> str | None:
    items = [(name, count) for name, count in counter.items() if name]
    if not items:
        return None
    items.sort(key=lambda item: (-item[1], item[0]))
    return items[0][0]
