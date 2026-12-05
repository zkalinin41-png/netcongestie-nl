from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from netcongestie.aggregates import GRADE_METHOD, build_aggregates, grade_for
from netcongestie.ask import grid_room
from netcongestie.cli import main
from netcongestie.client import CongestionData
from netcongestie.history import build_history
from netcongestie.lookup import search_records
from netcongestie.mcp_server import handle
from netcongestie.parsing import parse_postcodes
from netcongestie.pipeline import run_build, run_fetch
from netcongestie.screen import screen_csv
from netcongestie.store import colour_changes, write_changes
from netcongestie.supply import link_supply_id


def test_grade_boundaries_match_the_documented_scale() -> None:
    assert grade_for(0) == "A"
    assert grade_for(0.49) == "A"
    assert grade_for(0.5) == "B"
    assert grade_for(1.0) == "B"
    assert grade_for(1.25) == "C"
    assert grade_for(1.75) == "D"
    assert grade_for(2.25) == "E"
    assert grade_for(2.75) == "F"
    assert grade_for(3) == "F"
    assert "not an official score" in GRADE_METHOD


def test_unicode_place_names_round_trip_and_search() -> None:
    header = (
        "postcode;afname;opwek;voedingsgebied_id;voedingsgebied_naam;tennet_id;"
        "RNB_postcode;Gemeentecode;Gemeentenaam;provincie\n"
    )
    row = "8801AB;1;0;SN;Sneek;T;Liander;1;Súdwest-Fryslân;Fryslân\n"
    other = "5211AB;3;1;HT;Centrum;T;Enexis;1;’s-Hertogenbosch;Noord-Brabant\n"
    parsed, warnings = parse_postcodes(header + row + other)
    assert warnings == ()
    assert parsed[0].municipality == "Súdwest-Fryslân"
    blob = json.dumps({"name": parsed[1].municipality}, ensure_ascii=False)
    assert "’s-Hertogenbosch" in blob
    records: list[dict[str, object]] = [
        {
            "id": "pc4:5211:Enexis:offtake",
            "area_type": "postcode4",
            "area_id": "5211",
            "area_name": "Centrum",
            "municipality": "’s-Hertogenbosch",
            "province": "Noord-Brabant",
            "operator": "Enexis",
            "direction": "offtake",
        }
    ]
    assert search_records(records, "'s-Hertogenbosch")
    assert search_records(records, "5211 AB")[0]["area_id"] == "5211"


def test_supply_link_is_only_made_when_the_code_is_published() -> None:
    ids = {"GO", "BL", "OS UILENBURG 50-1i"}
    assert link_supply_id("GO - Goor", ids) == "GO"
    assert link_supply_id("BL Beilen", ids) == "BL"
    assert link_supply_id("OS UILENBURG 50-1i", ids) == "OS UILENBURG 50-1i"
    assert link_supply_id("Breukelen", ids) is None
    assert link_supply_id("Utrecht Merwede Kanaal", ids) is None


def test_empty_diff_says_nothing_changed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--demo", "--root", str(tmp_path)]) == 0
    capsys.readouterr()
    assert main(["--root", str(tmp_path), "diff"]) == 0
    text = capsys.readouterr().out
    assert "No changes since the last recorded snapshot." in text
    assert "Traceback" not in text


def test_colour_change_feeds_history_and_the_month(
    tmp_path: Path,
) -> None:
    run_fetch(tmp_path, demo=True)
    assert write_changes(tmp_path) == "initial"
    manifest_path = tmp_path / "data" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    snapshot = json.loads(
        (tmp_path / "data" / str(manifest["snapshot"])).read_text(encoding="utf-8")
    )
    for record in snapshot["records"]:
        if record["id"] == "pc4:7471:Coteq:offtake":
            record["status"] = "red"
            record["status_code"] = 3
    snapshot["retrieved_at"] = "2026-12-05T00:00:00Z"
    relative = "snapshots/next.json"
    (tmp_path / "data" / relative).write_text(json.dumps(snapshot), encoding="utf-8")
    manifest["snapshot"] = relative
    manifest["content_hash"] = "different-hash"
    manifest["retrieved_at"] = "2026-12-05T00:00:00Z"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    assert write_changes(tmp_path) == "update"
    document = build_history(tmp_path, today=date(2026, 12, 5))
    assert document["month_changes"]
    data = CongestionData.load(tmp_path)
    text = str(data.history("7471")["text"])
    assert "yellow" in text
    assert "red" in text
    run_build(tmp_path)
    atom = (tmp_path / "alerts.xml").read_text(encoding="utf-8")
    assert "<feed" in atom
    assert "yellow" in atom and "red" in atom
    feed = json.loads(
        (tmp_path / "api" / "feeds" / "operators" / "coteq.json").read_text(encoding="utf-8")
    )
    assert feed["items"]


def test_identical_maps_have_no_colour_change() -> None:
    area_id = "pc4:7471:Coteq:offtake"
    row: dict[str, object] = {"id": area_id, "status": "yellow", "status_code": 1}
    assert colour_changes({area_id: row}, {area_id: dict(row)}) == []


def test_ask_does_not_promise_a_connection() -> None:
    data = CongestionData.demo()
    answer = data.grid_room("7471 AB", mw=2, direction="offtake")
    assert answer["pc4"] == "7471"
    text = str(answer["text"]).lower()
    assert "indicative" in text
    assert "not a confirmation" in text
    assert "yes you can connect" not in text
    with pytest.raises(ValueError, match="zero or greater"):
        grid_room(data.records, "7471", mw=-1, direction="offtake")


def test_screen_reports_an_unknown_postcode_without_crashing() -> None:
    data = CongestionData.demo()
    report = screen_csv("postcode\n7471\n9999\nSúdwest-Fryslân\n", data.records)
    assert "7471" in report
    assert "not in this snapshot" in report
    assert "No local match" in report


def test_aggregates_skip_areas_with_no_colour() -> None:
    payload = build_aggregates(
        [
            {
                "area_type": "postcode4",
                "direction": "offtake",
                "status": "red",
                "municipality": "Goor",
                "province": "Overijssel",
            }
        ]
    )
    rows = payload["municipalities"]
    assert isinstance(rows, list)
    row = rows[0]
    assert isinstance(row, dict)
    assert row["grade"] == "F"


def test_mcp_grid_room_is_grounded() -> None:
    data = CongestionData.demo()
    response = handle(
        data,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "grid_room",
                "arguments": {"postcode": "7471AB", "mw": 2, "direction": "offtake"},
            },
        },
    )
    assert response is not None
    result = response["result"]
    assert isinstance(result, dict)
    content = result["content"]
    assert isinstance(content, list)
    first = content[0]
    assert isinstance(first, dict)
    text = str(first["text"]).lower()
    assert "indicative" in text
    assert "not a confirmation" in text


def test_lookup_cli_on_the_demo(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--demo", "--root", str(tmp_path), "lookup", "7471"]) == 0
    text = capsys.readouterr().out
    assert "7471" in text
    assert "Coteq" in text
    assert "Traceback" not in text
