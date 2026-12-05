"""Write the JSON products the site and the feeds share."""

from __future__ import annotations

from pathlib import Path

from netcongestie.aggregates import build_aggregates
from netcongestie.alerts import write_feeds
from netcongestie.api_v1 import write_api_v1
from netcongestie.exports import to_csv, to_geojson
from netcongestie.history import build_history
from netcongestie.resources import dump_json
from netcongestie.supply import supply_index
from netcongestie.textutil import as_str


def write_products(
    output: Path,
    root: Path,
    records: list[dict[str, object]],
    payload: dict[str, object],
    *,
    retrieved_at: object,
) -> None:
    history = build_history(root)
    write_api_v1(output, records, history, payload)
    dump_json(output / "api" / "history.json", history)
    dump_json(output / "api" / "aggregates.json", build_aggregates(records))
    dump_json(output / "api" / "supply.json", supply_index(records))
    dump_json(output / "api" / "export.geojson", to_geojson(records))
    csv_path = output / "api" / "export.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(to_csv(records), encoding="utf-8")
    write_feeds(output, records, history, retrieved_at=as_str(retrieved_at))
