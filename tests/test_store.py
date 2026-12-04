from __future__ import annotations

from pathlib import Path

from netcongestie.pipeline import run_fetch
from netcongestie.store import content_hash, diff_maps, write_changes, write_snapshot


def test_diff_reports_a_status_change() -> None:
    previous = {"pc4:7471:Coteq:offtake": {"id": "pc4:7471:Coteq:offtake", "status_code": 1}}
    current = {"pc4:7471:Coteq:offtake": {"id": "pc4:7471:Coteq:offtake", "status_code": 3}}
    result = diff_maps(previous, current)
    assert result.changed == 1
    assert result.added == 0
    assert result.sample[0].field == "status_code"
    assert result.sample[0].before == 1
    assert result.sample[0].after == 3


def test_unchanged_snapshot_is_not_rewritten(tmp_path: Path) -> None:
    first = run_fetch(tmp_path, demo=True)
    digest = content_hash(first)
    again, changed = write_snapshot(tmp_path, first)
    assert changed is False
    assert again.content_hash == digest
    snapshots = list((tmp_path / "data" / "snapshots").glob("*.json"))
    assert len(snapshots) == 1


def test_changelog_initial_then_quiet(tmp_path: Path) -> None:
    run_fetch(tmp_path, demo=True)
    assert write_changes(tmp_path) == "initial"
    assert write_changes(tmp_path) == "unchanged"
    lines = (tmp_path / "data" / "changes.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert '"type":"initial"' in lines[0]
