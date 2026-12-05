"""Read a local snapshot and answer questions. No network and no API key.

>>> from pathlib import Path
>>> from netcongestie.client import CongestionData
>>> data = CongestionData.load(Path("."))
>>> data.grid_room("7471AB", mw=2, direction="offtake")["room"]
"""

from __future__ import annotations

import contextlib
import io
from datetime import UTC, datetime
from pathlib import Path

from netcongestie.aggregates import build_aggregates
from netcongestie.ask import format_answer, grid_room
from netcongestie.exports import to_csv, to_geojson
from netcongestie.history import build_history, empty_history, format_history, history_for
from netcongestie.lookup import format_lookup, lookup_note, search_records
from netcongestie.screen import screen_csv
from netcongestie.store import load_current_dataset_json
from netcongestie.textutil import as_str


class CongestionData:
    """In-memory view of one normalized snapshot."""

    def __init__(self, payload: dict[str, object], *, root: Path | None) -> None:
        self.payload = payload
        self.root = root
        records = payload.get("records")
        self.records: list[dict[str, object]] = []
        if isinstance(records, list):
            self.records = [item for item in records if isinstance(item, dict)]
        self.retrieved_at = as_str(payload.get("retrieved_at"))
        self.is_demo = payload.get("demo") is True

    @classmethod
    def load(cls, root: Path) -> CongestionData:
        return cls(load_current_dataset_json(root), root=root)

    @classmethod
    def demo(cls) -> CongestionData:
        from netcongestie.pipeline import assemble_dataset

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            dataset = assemble_dataset(Path("."), demo=True)
        return cls(dataset.to_json(), root=None)

    def lookup(self, query: str) -> dict[str, object]:
        matches = search_records(self.records, query)
        return {
            "query": query,
            "note": lookup_note(query),
            "matches": matches,
            "text": format_lookup(query, matches),
        }

    def grid_room(self, postcode: str, mw: float, direction: str = "offtake") -> dict[str, object]:
        answer = grid_room(self.records, postcode, mw, direction)
        answer["text"] = format_answer(answer)
        return answer

    def history(self, query: str) -> dict[str, object]:
        document = self._history_document()
        result = history_for(document, self.records, query)
        result["text"] = format_history(result)
        result["month"] = document.get("month")
        result["month_changes"] = document.get("month_changes")
        return result

    def aggregates(self) -> dict[str, object]:
        return build_aggregates(self.records)

    def screen(self, csv_text: str, *, geocode: bool = False) -> str:
        geocoder = None
        if geocode:
            from netcongestie.geocode import geocode_postcode

            geocoder = geocode_postcode
        return screen_csv(csv_text, self.records, geocoder=geocoder)

    def geojson(self) -> dict[str, object]:
        return to_geojson(self.records)

    def csv(self) -> str:
        return to_csv(self.records)

    def _history_document(self) -> dict[str, object]:
        if self.root is None:
            return empty_history(self.retrieved_at, today=datetime.now(UTC).date())
        return build_history(self.root)
