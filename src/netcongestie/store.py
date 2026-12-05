"""Snapshots, content hashes, and change logs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from netcongestie.errors import DataError
from netcongestie.models import ChangeSample, Dataset, DiffResult, Record
from netcongestie.resources import load_json_text

_COMPARE_FIELDS = (
    "status_code",
    "status",
    "pc6_count",
    "capacity_mw",
    "required_mw",
    "queue_mw",
    "queue_requests",
    "forecast_mw",
    "expected_year_resolved",
    "lat",
    "lon",
)
_SAMPLE_LIMIT = 80


def content_hash(dataset: Dataset) -> str:
    payload = []
    for record in dataset.records:
        item = record.to_json()
        item.pop("retrieved_at", None)
        payload.append(item)
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def data_dir(root: Path) -> Path:
    return root / "data"


def manifest_path(root: Path) -> Path:
    return data_dir(root) / "manifest.json"


def write_snapshot(root: Path, dataset: Dataset) -> tuple[Dataset, bool]:
    """Write a snapshot when the normalized content changed.

    Returns the dataset (with content_hash filled) and whether a new file was written.
    An unchanged hash leaves the previous snapshot in place.
    """

    digest = content_hash(dataset)
    stamped = Dataset(
        schema_version=dataset.schema_version,
        retrieved_at=dataset.retrieved_at,
        demo=dataset.demo,
        demo_note=dataset.demo_note,
        indicative=dataset.indicative,
        attribution=dataset.attribution,
        sources=dataset.sources,
        warnings=dataset.warnings,
        records=dataset.records,
        content_hash=digest,
    )
    current = read_manifest(root)
    same_hash = current is not None and current.get("content_hash") == digest
    same_mode = current is not None and current.get("demo") == dataset.demo
    if same_hash and same_mode:
        print(f"Snapshot unchanged ({digest[:12]}).")
        return stamped, False
    stamp = dataset.retrieved_at.replace("-", "").replace(":", "")
    relative = f"snapshots/{stamp}.json"
    path = data_dir(root) / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_dumps(stamped.to_json()), encoding="utf-8")
    manifest = {
        "snapshot": relative,
        "content_hash": digest,
        "retrieved_at": dataset.retrieved_at,
        "record_count": len(dataset.records),
        "demo": dataset.demo,
    }
    manifest_path(root).parent.mkdir(parents=True, exist_ok=True)
    manifest_path(root).write_text(_dumps(manifest), encoding="utf-8")
    print(f"Wrote {path} ({len(dataset.records)} records, {digest[:12]}).")
    return stamped, True


def read_manifest(root: Path) -> dict[str, object] | None:
    path = manifest_path(root)
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise DataError("manifest.json is not valid UTF-8.") from exc
    payload = load_json_text(text, source="manifest.json")
    if not isinstance(payload, dict):
        raise DataError("manifest.json is not a JSON object.")
    return {str(key): value for key, value in payload.items()}


def load_dataset_records(path: Path) -> dict[str, dict[str, object]]:
    if not path.is_file():
        raise FileNotFoundError(f"Snapshot file {path.name} is missing. Run fetch again.")
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise DataError(f"Snapshot file {path.name} is not valid UTF-8.") from exc
    payload = load_json_text(text, source=path.name)
    if not isinstance(payload, dict):
        raise DataError(f"Snapshot file {path.name} is not a JSON object.")
    records = payload.get("records")
    if not isinstance(records, list):
        return {}
    indexed: dict[str, dict[str, object]] = {}
    for item in records:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            indexed[str(item["id"])] = {str(key): value for key, value in item.items()}
    return indexed


def diff_maps(
    previous: dict[str, dict[str, object]],
    current: dict[str, dict[str, object]],
) -> DiffResult:
    added = sorted(set(current) - set(previous))
    removed = sorted(set(previous) - set(current))
    sample: list[ChangeSample] = []
    changed_ids: list[str] = []
    for key in sorted(set(previous) & set(current)):
        before = previous[key]
        after = current[key]
        fields = [field for field in _COMPARE_FIELDS if before.get(field) != after.get(field)]
        if not fields:
            continue
        changed_ids.append(key)
        for field in fields:
            if len(sample) < _SAMPLE_LIMIT:
                sample.append(
                    ChangeSample(
                        id=key,
                        field=field,
                        before=before.get(field),
                        after=after.get(field),
                    )
                )
    for key in added:
        if len(sample) < _SAMPLE_LIMIT:
            sample.append(ChangeSample(id=key, field="record", before=None, after="added"))
    for key in removed:
        if len(sample) < _SAMPLE_LIMIT:
            sample.append(ChangeSample(id=key, field="record", before="removed", after=None))
    total_events = (
        len(added)
        + len(removed)
        + sum(
            1
            for key in changed_ids
            for field in _COMPARE_FIELDS
            if previous[key].get(field) != current[key].get(field)
        )
    )
    return DiffResult(
        added=len(added),
        removed=len(removed),
        changed=len(changed_ids),
        sample=tuple(sample),
        sample_truncated=total_events > len(sample),
    )


def colour_changes(
    previous: dict[str, dict[str, object]],
    current: dict[str, dict[str, object]],
) -> list[dict[str, object]]:
    """Every status change, including areas that appeared or disappeared."""

    events: list[dict[str, object]] = []
    for key in sorted(set(previous) & set(current)):
        event = _colour_event(current[key], previous[key], current[key])
        if event is not None:
            events.append(event)
    for key in sorted(set(current) - set(previous)):
        event = _colour_event(current[key], {}, current[key])
        if event is not None:
            events.append(event)
    for key in sorted(set(previous) - set(current)):
        before = previous[key]
        event = _colour_event(before, before, {})
        if event is not None:
            events.append(event)
    return events


def _colour_event(
    identity: dict[str, object],
    before: dict[str, object],
    after: dict[str, object],
) -> dict[str, object] | None:
    before_status = before.get("status")
    after_status = after.get("status")
    before_code = before.get("status_code")
    after_code = after.get("status_code")
    if before_status == after_status and before_code == after_code:
        return None
    if (
        before_status is None
        and after_status is None
        and before_code is None
        and after_code is None
    ):
        return None
    return {
        "id": identity.get("id"),
        "area_id": identity.get("area_id"),
        "area_type": identity.get("area_type"),
        "operator": identity.get("operator"),
        "direction": identity.get("direction"),
        "area_name": identity.get("area_name"),
        "before_status": before_status,
        "after_status": after_status,
        "before_code": before_code,
        "after_code": after_code,
    }


def write_changes(root: Path) -> str:
    """Append a changelog line for the current manifest, if it is new."""

    manifest = read_manifest(root)
    if manifest is None:
        raise FileNotFoundError("No snapshot yet. Run fetch first.")
    snapshot = load_current_dataset_json(root)
    log_path = data_dir(root) / "changes.jsonl"
    previous_entry = _last_jsonl(log_path)
    digest = manifest.get("content_hash")
    snapshot_name = manifest.get("snapshot")
    if not isinstance(digest, str) or not isinstance(snapshot_name, str):
        raise FileNotFoundError("manifest.json is missing content_hash or snapshot.")
    retrieved_at = snapshot.get("retrieved_at")
    demo = snapshot.get("demo") is True
    records = snapshot.get("records")
    record_count = len(records) if isinstance(records, list) else 0
    if not isinstance(retrieved_at, str):
        raise FileNotFoundError("Snapshot is missing retrieved_at.")
    if previous_entry is None:
        line = {
            "type": "initial",
            "retrieved_at": retrieved_at,
            "content_hash": digest,
            "snapshot": snapshot_name,
            "records": record_count,
            "demo": demo,
        }
        _append(log_path, line)
        print(f"Recorded initial snapshot in {log_path}.")
        return "initial"
    if previous_entry.get("content_hash") == digest:
        print("No changes since the last recorded snapshot.")
        return "unchanged"
    previous_name = previous_entry.get("snapshot")
    if not isinstance(previous_name, str):
        raise FileNotFoundError("The previous changelog line has no snapshot name.")
    previous_path = data_dir(root) / previous_name
    if not previous_path.is_file():
        raise FileNotFoundError(
            f"Previous snapshot {previous_name} is missing, so the changelog cannot be diffed."
        )
    previous_records = load_dataset_records(previous_path)
    current_records = load_dataset_records(data_dir(root) / snapshot_name)
    result = diff_maps(previous_records, current_records)
    colours = colour_changes(previous_records, current_records)
    line = {
        "type": "update",
        "retrieved_at": retrieved_at,
        "content_hash": digest,
        "snapshot": snapshot_name,
        "previous_snapshot": previous_name,
        "added": result.added,
        "removed": result.removed,
        "changed": result.changed,
        "sample": [item.to_json() for item in result.sample],
        "sample_truncated": result.sample_truncated,
        "colour_changes": colours,
        "demo": demo,
    }
    _append(log_path, line)
    if result.added == 0 and result.removed == 0 and result.changed == 0:
        print("Snapshot content changed, with no differences in the tracked fields.")
    else:
        print(f"Changes: {result.added} added, {result.removed} removed, {result.changed} changed.")
    if colours:
        print(f"Colour changes: {len(colours)}.")
    return "update"


def load_current_dataset_json(root: Path) -> dict[str, object]:
    manifest = read_manifest(root)
    if manifest is None or not isinstance(manifest.get("snapshot"), str):
        raise FileNotFoundError("No snapshot yet. Run fetch first.")
    snapshot_name = str(manifest["snapshot"])
    snapshot_path = data_dir(root) / snapshot_name
    if not snapshot_path.is_file():
        raise FileNotFoundError(f"Snapshot file {snapshot_name} is missing. Run fetch again.")
    try:
        text = snapshot_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise DataError(f"Snapshot file {snapshot_path.name} is not valid UTF-8.") from exc
    payload = load_json_text(text, source=snapshot_path.name)
    if not isinstance(payload, dict):
        raise DataError(f"Snapshot file {snapshot_path.name} is not a JSON object.")
    return {str(key): value for key, value in payload.items()}


def _last_jsonl(path: Path) -> dict[str, object] | None:
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise DataError("changes.jsonl is not valid UTF-8.") from exc
    last = ""
    line_no = 0
    for number, line in enumerate(text.splitlines(), start=1):
        if line.strip():
            last = line
            line_no = number
    if not last:
        return None
    payload = load_json_text(last, source=f"changes.jsonl line {line_no}")
    if not isinstance(payload, dict):
        raise DataError(f"changes.jsonl line {line_no} is not a JSON object.")
    return {str(key): value for key, value in payload.items()}


def _append(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")


def _dumps(payload: dict[str, object]) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"


def record_index(records: tuple[Record, ...]) -> dict[str, dict[str, object]]:
    return {record.id: record.to_json() for record in records}
