"""Shared data types for fetchers, the normalizer, and the snapshot writer."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

SCHEMA_VERSION = 1

STATUS_BY_CODE: dict[int, tuple[str, str]] = {
    -1: ("no_information", "Geen beschikbare informatie"),
    0: ("transparent", "Transparant"),
    1: ("yellow", "Geel"),
    2: ("orange", "Oranje"),
    3: ("red", "Rood"),
}

DIRECTION_NL: dict[str, str] = {
    "offtake": "afname",
    "feed_in": "invoeding",
}


@dataclass(frozen=True, slots=True)
class FetchContext:
    """Inputs shared by every source fetcher."""

    demo: bool
    root: Path
    needed_postcodes: frozenset[str] = frozenset()


@dataclass(frozen=True, slots=True)
class Postcode6Row:
    postcode: str
    afname: int
    opwek: int
    supply_area_id: str
    supply_area_name: str
    operator: str
    municipality: str
    province: str


@dataclass(frozen=True, slots=True)
class SupplyAreaRow:
    area_id: str
    year: int | None
    operator: str
    province: str
    capacity_feed_in: float | None
    capacity_offtake: float | None
    required_feed_in: float | None
    required_offtake: float | None
    requests_feed_in: float | None
    requests_offtake: float | None
    queue_feed_in: float | None
    queue_offtake: float | None
    forecast_feed_in: float | None
    forecast_offtake: float | None
    info: str
    detail_url: str
    resolved_feed_in: int | None
    resolved_offtake: int | None
    period_start: str
    period_end: str
    quarter: str


@dataclass(frozen=True, slots=True)
class SourceInfo:
    id: str
    title: str
    source_url: str
    license: str
    license_url: str
    attribution: str
    retrieved_at: str
    description: str

    def to_json(self) -> dict[str, object]:
        return {
            "id": self.id,
            "title": self.title,
            "source_url": self.source_url,
            "license": self.license,
            "license_url": self.license_url,
            "attribution": self.attribution,
            "retrieved_at": self.retrieved_at,
            "description": self.description,
        }


@dataclass(frozen=True, slots=True)
class FetchResult:
    """What one fetcher returns. Unused collections stay empty."""

    source_id: str
    warnings: tuple[str, ...] = ()
    postcodes: tuple[Postcode6Row, ...] = ()
    supply_areas: tuple[SupplyAreaRow, ...] = ()
    centroids: dict[str, tuple[float, float]] | None = None
    centroid_retrieved_at: str | None = None


@dataclass(frozen=True, slots=True)
class Record:
    id: str
    area_type: str
    area_id: str
    area_name: str | None
    operator: str
    direction: str
    direction_nl: str
    status_code: int | None
    status: str | None
    status_label_nl: str | None
    source: str
    retrieved_at: str
    source_url: str
    license: str
    license_url: str
    pc6_count: int | None = None
    status_counts: dict[str, int] | None = None
    municipality: str | None = None
    province: str | None = None
    year: int | None = None
    capacity_mw: float | None = None
    required_mw: float | None = None
    queue_mw: float | None = None
    queue_requests: float | None = None
    forecast_mw: float | None = None
    expected_year_resolved: int | None = None
    period_start: str | None = None
    period_end: str | None = None
    quarter: str | None = None
    detail_url: str | None = None
    note: str | None = None
    supply_area_id: str | None = None
    lat: float | None = None
    lon: float | None = None
    geometry_source: str | None = None
    geometry_source_url: str | None = None
    geometry_license: str | None = None
    geometry_attribution: str | None = None

    def to_json(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "id": self.id,
            "area_type": self.area_type,
            "area_id": self.area_id,
            "area_name": self.area_name,
            "operator": self.operator,
            "direction": self.direction,
            "direction_nl": self.direction_nl,
            "status_code": self.status_code,
            "status": self.status,
            "status_label_nl": self.status_label_nl,
            "source": self.source,
            "retrieved_at": self.retrieved_at,
            "source_url": self.source_url,
            "license": self.license,
            "license_url": self.license_url,
        }
        optional: dict[str, object] = {
            "pc6_count": self.pc6_count,
            "status_counts": self.status_counts,
            "municipality": self.municipality,
            "province": self.province,
            "year": self.year,
            "capacity_mw": _number(self.capacity_mw),
            "required_mw": _number(self.required_mw),
            "queue_mw": _number(self.queue_mw),
            "queue_requests": _number(self.queue_requests),
            "forecast_mw": _number(self.forecast_mw),
            "expected_year_resolved": self.expected_year_resolved,
            "period_start": self.period_start or None,
            "period_end": self.period_end or None,
            "quarter": self.quarter or None,
            "detail_url": self.detail_url or None,
            "note": self.note or None,
            "supply_area_id": self.supply_area_id,
            "lat": self.lat,
            "lon": self.lon,
            "geometry_source": self.geometry_source,
            "geometry_source_url": self.geometry_source_url,
            "geometry_license": self.geometry_license,
            "geometry_attribution": self.geometry_attribution,
        }
        for key, value in optional.items():
            if value is not None and value != "":
                payload[key] = value
        return payload


@dataclass(frozen=True, slots=True)
class Dataset:
    schema_version: int
    retrieved_at: str
    demo: bool
    demo_note: str | None
    indicative: bool
    attribution: str
    sources: tuple[SourceInfo, ...]
    warnings: tuple[str, ...]
    records: tuple[Record, ...]
    content_hash: str = ""

    def counts(self) -> dict[str, object]:
        by_type: dict[str, int] = {}
        by_operator: dict[str, int] = {}
        by_status: dict[str, int] = {}
        located = 0
        for record in self.records:
            by_type[record.area_type] = by_type.get(record.area_type, 0) + 1
            by_operator[record.operator] = by_operator.get(record.operator, 0) + 1
            if record.status is not None:
                by_status[record.status] = by_status.get(record.status, 0) + 1
            if record.lat is not None:
                located += 1
        return {
            "records": len(self.records),
            "located_points": located,
            "by_area_type": dict(sorted(by_type.items())),
            "by_operator": dict(sorted(by_operator.items())),
            "by_status": dict(sorted(by_status.items())),
        }

    def to_json(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "dataset": "netcongestie-nl",
            "retrieved_at": self.retrieved_at,
            "content_hash": self.content_hash,
            "demo": self.demo,
            "demo_note": self.demo_note,
            "indicative": self.indicative,
            "attribution": self.attribution,
            "sources": [source.to_json() for source in self.sources],
            "warnings": list(self.warnings),
            "counts": self.counts(),
            "records": [record.to_json() for record in self.records],
        }


@dataclass(frozen=True, slots=True)
class ChangeSample:
    id: str
    field: str
    before: object
    after: object

    def to_json(self) -> dict[str, object]:
        return {
            "id": self.id,
            "field": self.field,
            "before": self.before,
            "after": self.after,
        }


@dataclass(frozen=True, slots=True)
class DiffResult:
    added: int
    removed: int
    changed: int
    sample: tuple[ChangeSample, ...] = field(default_factory=tuple)
    sample_truncated: bool = False


def _number(value: float | None) -> int | float | None:
    """Serialize a parsed source number without binary-looking tails.

    Megawatt fields in the capacity-map CSV are decimal commas. A few published
    values already look like binary noise (for example 55,260999999999996).
    Rounding to 6 decimal places keeps watt-level precision for a megawatt figure.
    """

    if value is None:
        return None
    rounded = round(value, 6)
    if rounded == int(rounded):
        return int(rounded)
    return rounded
