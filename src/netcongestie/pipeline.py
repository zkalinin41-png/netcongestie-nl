"""Fetch, diff, and build steps used by the CLI."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from netcongestie.fetchers.capaciteitskaart import CapaciteitskaartFetcher
from netcongestie.fetchers.http import FetchError
from netcongestie.fetchers.pdok_pc4 import PdokPostcode4Fetcher
from netcongestie.models import Dataset, FetchContext
from netcongestie.normalize import build_dataset
from netcongestie.resources import load_manifest
from netcongestie.site_build import build_site
from netcongestie.store import read_manifest, write_changes, write_snapshot


def assemble_dataset(root: Path, *, demo: bool) -> Dataset:
    """Fetch and normalize. Does not write a snapshot."""

    if demo:
        manifest = load_manifest()
        retrieved = manifest.get("retrieved_at")
        note = manifest.get("note")
        if not isinstance(retrieved, str) or not isinstance(note, str):
            raise FetchError("Fixture manifest is missing retrieved_at or note.")
        retrieved_at = retrieved
        demo_note = note
    else:
        retrieved_at = datetime.now(UTC).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
        demo_note = None
    capacity = CapaciteitskaartFetcher().fetch(FetchContext(demo=demo, root=root))
    needed = frozenset(
        row.postcode[:4]
        for row in capacity.postcodes
        if len(row.postcode) >= 4 and row.postcode[:4].isdigit()
    )
    geometry = PdokPostcode4Fetcher().fetch(
        FetchContext(demo=demo, root=root, needed_postcodes=needed)
    )
    return build_dataset(
        capacity,
        geometry,
        retrieved_at=retrieved_at,
        demo=demo,
        demo_note=demo_note,
    )


def run_fetch(root: Path, *, demo: bool) -> Dataset:
    _guard_demo(root, demo=demo)
    dataset = assemble_dataset(root, demo=demo)
    stored, _changed = write_snapshot(root, dataset)
    return stored


def run_diff(root: Path) -> str:
    return write_changes(root)


def run_build(root: Path) -> Path:
    return build_site(root)


def run_all(root: Path, *, demo: bool) -> None:
    run_fetch(root, demo=demo)
    run_diff(root)
    output = run_build(root)
    if demo:
        print()
        print("Demo finished. This is a partial snapshot of real recorded responses,")
        print("not the full national dataset. Open:")
        print(f"  {output / 'index.html'}")


def _guard_demo(root: Path, *, demo: bool) -> None:
    if not demo:
        return
    manifest = read_manifest(root)
    if manifest is not None and manifest.get("demo") is not True:
        raise FetchError(
            f"Refusing to write demo output over the dataset at {root}. "
            "Use a different --root (the default is ./demo-site)."
        )
