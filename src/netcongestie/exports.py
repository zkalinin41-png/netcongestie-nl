"""GeoJSON and CSV exports of the normalized snapshot."""

from __future__ import annotations

import csv
import io

_COLUMNS = (
    "id",
    "area_type",
    "area_id",
    "area_name",
    "operator",
    "direction",
    "status_code",
    "status",
    "municipality",
    "province",
    "lat",
    "lon",
    "pc6_count",
    "supply_area_id",
    "capacity_mw",
    "queue_mw",
    "queue_requests",
    "expected_year_resolved",
)


def to_csv(records: list[dict[str, object]]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=_COLUMNS, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    for record in records:
        writer.writerow({column: _cell(record.get(column)) for column in _COLUMNS})
    return buffer.getvalue()


def to_geojson(records: list[dict[str, object]]) -> dict[str, object]:
    features: list[dict[str, object]] = []
    for record in records:
        lat = record.get("lat")
        lon = record.get("lon")
        if isinstance(lat, bool) or isinstance(lon, bool):
            continue
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            continue
        properties = {
            key: record.get(key)
            for key in (
                "id",
                "area_id",
                "area_name",
                "operator",
                "direction",
                "status",
                "status_code",
                "municipality",
                "province",
                "pc6_count",
                "supply_area_id",
            )
            if record.get(key) is not None
        }
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": properties,
            }
        )
    return {
        "type": "FeatureCollection",
        "note": (
            "One point per postcode4 direction with a CBS centroid. "
            "Supply areas have no point because the source publishes no polygon. "
            "Indicative only."
        ),
        "features": features,
    }


def _cell(value: object) -> str:
    if value is None:
        return ""
    return str(value)
