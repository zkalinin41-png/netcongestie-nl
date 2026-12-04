from __future__ import annotations

from pathlib import Path

from netcongestie.fetchers.capaciteitskaart import LICENSE_URL, PC6_URL
from netcongestie.fetchers.pdok_pc4 import PdokPostcode4Fetcher
from netcongestie.models import Dataset, FetchContext
from netcongestie.normalize import build_dataset
from netcongestie.parsing import parse_postcodes
from netcongestie.pipeline import run_fetch


def _demo_dataset() -> Dataset:
    from netcongestie.fetchers.capaciteitskaart import CapaciteitskaartFetcher
    from netcongestie.resources import load_manifest

    manifest = load_manifest()
    capacity = CapaciteitskaartFetcher().fetch(FetchContext(demo=True, root=Path(".")))
    needed = frozenset(row.postcode[:4] for row in capacity.postcodes)
    geometry = PdokPostcode4Fetcher().fetch(
        FetchContext(demo=True, root=Path("."), needed_postcodes=needed)
    )
    return build_dataset(
        capacity,
        geometry,
        retrieved_at=str(manifest["retrieved_at"]),
        demo=True,
        demo_note=str(manifest["note"]),
    )


def test_excerpt_parses_real_coteq_row() -> None:
    dataset = _demo_dataset()
    record = next(item for item in dataset.records if item.id == "pc4:7471:Coteq:offtake")
    assert record.status_code == 1
    assert record.status == "yellow"
    assert record.status_label_nl == "Geel"
    assert record.direction_nl == "afname"
    assert record.area_name == "GO - Goor"
    assert record.municipality == "Hof van Twente"
    assert record.province == "Overijssel"
    assert record.pc6_count == 5
    assert record.source_url == PC6_URL
    assert record.license_url == LICENSE_URL
    assert record.lat is not None and record.lon is not None
    assert 50.5 < record.lat < 53.7
    assert 3.2 < record.lon < 7.4
    assert record.geometry_license == "CC-BY-4.0"


def test_feed_in_uses_opwek_column() -> None:
    dataset = _demo_dataset()
    record = next(item for item in dataset.records if item.id == "pc4:7571:Coteq:feed_in")
    assert record.status_code == 2
    assert record.status == "orange"
    assert record.direction_nl == "invoeding"


def test_supply_area_keeps_published_operator_string() -> None:
    dataset = _demo_dataset()
    postcode = next(item for item in dataset.records if item.id == "pc4:7471:Coteq:offtake")
    supply = next(item for item in dataset.records if item.id == "supply:GO:2026:feed_in")
    assert postcode.operator == "Coteq"
    assert supply.operator == "Coteq, Enexis"
    assert supply.status_code is None
    assert supply.capacity_mw is not None
    assert abs(supply.capacity_mw - 86.39) < 1e-6
    assert supply.detail_url is not None
    assert supply.detail_url.startswith("https://")


def test_every_record_has_provenance() -> None:
    dataset = _demo_dataset()
    assert dataset.demo is True
    assert dataset.indicative is True
    assert "gezamenlijke netbeheerders 2026" in dataset.attribution
    assert len(dataset.records) == 56
    for record in dataset.records:
        assert record.source == "capaciteitskaart"
        assert record.source_url.startswith("https://")
        assert record.license
        assert record.license_url.startswith("https://")
        assert record.retrieved_at == "2026-12-04T15:45:00Z"


def test_empty_postcode_row_is_kept() -> None:
    header = (
        "postcode;afname;opwek;voedingsgebied_id;voedingsgebied_naam;tennet_id;"
        "RNB_postcode;Gemeentecode;Gemeentenaam;provincie\n"
    )
    rows, warnings = parse_postcodes(header + ";-1;-1;TT219_10_B;;;Stedin;;;\n")
    assert warnings == ()
    assert len(rows) == 1
    assert rows[0].postcode == ""
    assert rows[0].operator == "Stedin"
    assert rows[0].afname == -1


def test_invalid_colour_is_skipped_not_invented() -> None:
    text = (
        "postcode;afname;opwek;voedingsgebied_id;voedingsgebied_naam;tennet_id;"
        "RNB_postcode;Gemeentecode;Gemeentenaam;provincie\n"
        "1234AB;9;0;X;Name;T;Liander;1;Plaats;Drenthe\n"
        "1234AC;0;3;X;Name;T;Liander;1;Plaats;Drenthe\n"
    )
    rows, warnings = parse_postcodes(text)
    assert len(rows) == 1
    assert rows[0].postcode == "1234AC"
    assert warnings


def test_highest_known_colour_wins() -> None:
    from collections import Counter

    from netcongestie.normalize import _worst

    assert _worst(Counter({-1: 3, 0: 1, 2: 4})) == 2
    assert _worst(Counter({-1: 2})) == -1


def test_worst_code_ignores_missing_when_another_exists(tmp_path: Path) -> None:
    dataset = run_fetch(tmp_path, demo=True)
    mixed = [
        item for item in dataset.records if item.area_id == "7471" and item.direction == "offtake"
    ]
    assert len(mixed) == 1
    assert mixed[0].status_counts == {"1": 5}
