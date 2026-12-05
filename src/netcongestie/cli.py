"""Command line: fetch, build, search, ask, and an offline demo."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from netcongestie import __version__
from netcongestie.client import CongestionData
from netcongestie.fetchers.http import FetchError
from netcongestie.geocode import ATTRIBUTION, geocode_address
from netcongestie.mcp_server import serve
from netcongestie.notify import notify
from netcongestie.pipeline import run_all, run_build, run_diff, run_fetch


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="netcongestie",
        description=(
            "Build a normalized dataset of Dutch electricity grid congestion "
            "from public, reuse-permitted sources."
        ),
    )
    parser.add_argument("--version", action="version", version=f"netcongestie-nl {__version__}")
    parser.add_argument(
        "--demo",
        action="store_true",
        help=(
            "Use the bundled recorded fixtures instead of the network. "
            "The fixtures are a partial real snapshot, not the full country."
        ),
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Data directory. Defaults to the current directory, or ./demo-site with --demo.",
    )
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("fetch", help="Download sources and write a snapshot if content changed.")
    subparsers.add_parser("diff", help="Append data/changes.jsonl when the snapshot is new.")
    subparsers.add_parser("build", help="Write the static JSON API and map.")
    lookup = subparsers.add_parser("lookup", help="Find a postcode, place, or supply area.")
    lookup.add_argument("query")
    lookup.add_argument("--json", action="store_true", help="Print JSON instead of text.")
    lookup.add_argument(
        "--geocode",
        action="store_true",
        help="If nothing local matches, ask PDOK Locatieserver (needs network).",
    )
    history = subparsers.add_parser(
        "history", help="Colour changes for one area from changes.jsonl."
    )
    history.add_argument("query")
    screen = subparsers.add_parser(
        "screen", help="Turn a CSV of postcodes into a congestion report."
    )
    screen.add_argument("csv", type=Path)
    screen.add_argument("--output", type=Path, default=None)
    screen.add_argument("--geocode", action="store_true")
    export = subparsers.add_parser("export", help="Write GeoJSON or CSV for the current snapshot.")
    export.add_argument("--format", choices=("csv", "geojson"), default="csv")
    export.add_argument("--output", type=Path, default=None)
    ask = subparsers.add_parser(
        "ask", help="What the published colour implies for a megawatt request."
    )
    ask.add_argument("postcode")
    ask.add_argument("--mw", type=float, required=True)
    ask.add_argument("--direction", default="offtake")
    subparsers.add_parser("mcp", help="Serve the snapshot to an MCP client on stdin.")
    note = subparsers.add_parser(
        "notify", help="Report colour changes. Optionally open a GitHub issue."
    )
    note.add_argument("--open-issue", action="store_true")
    args = parser.parse_args(argv)
    if args.command is None and not args.demo:
        parser.print_help()
        return 2
    root = _root(args.root, demo=args.demo)
    try:
        if args.command is None:
            run_all(root, demo=True)
            return 0
        if args.command == "fetch":
            run_fetch(root, demo=args.demo)
            return 0
        if args.command == "diff":
            run_diff(root)
            return 0
        if args.command == "build":
            run_build(root)
            return 0
        if args.command == "mcp":
            serve(_load(root, demo=args.demo))
            return 0
        if args.command == "notify":
            return notify(root, open_issue=args.open_issue)
        data = _load(root, demo=args.demo)
        if args.command == "lookup":
            return _lookup(data, args.query, as_json=args.json, geocode=args.geocode)
        if args.command == "history":
            result = data.history(args.query)
            print(result["text"])
            matches = result.get("matches")
            events = result.get("events")
            if not matches and not events:
                return 1
            return 0
        if args.command == "screen":
            text = args.csv.read_text(encoding="utf-8")
            report = data.screen(text, geocode=args.geocode)
            if args.output is None:
                print(report, end="")
            else:
                args.output.write_text(report, encoding="utf-8")
                print(f"Wrote {args.output}")
            return 0
        if args.command == "export":
            body = data.csv() if args.format == "csv" else _pretty(data.geojson())
            if args.output is None:
                print(body, end="" if body.endswith("\n") else "\n")
            else:
                args.output.write_text(
                    body if body.endswith("\n") else body + "\n", encoding="utf-8"
                )
                print(f"Wrote {args.output}")
            return 0
        if args.command == "ask":
            answer = data.grid_room(args.postcode, args.mw, args.direction)
            print(answer["text"])
            return 0
        parser.print_help()
        return 2
    except (FetchError, FileNotFoundError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}")
        return 1
    except Exception as exc:
        print(f"error: {type(exc).__name__}: {exc}")
        return 1


def _load(root: Path, *, demo: bool) -> CongestionData:
    if demo:
        return CongestionData.demo()
    return CongestionData.load(root)


def _lookup(data: CongestionData, query: str, *, as_json: bool, geocode: bool) -> int:
    found = data.lookup(query)
    matches = found["matches"]
    note = found.get("note")
    if not matches and geocode:
        hit = geocode_address(query)
        found = data.lookup(hit.postcode)
        prefix = f"PDOK Locatieserver: {hit.label} -> {hit.postcode}. {ATTRIBUTION}"
        if as_json:
            payload = {"geocode": prefix, "matches": found["matches"]}
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print(prefix)
            print(found["text"])
        return 0 if found["matches"] else 1
    if as_json:
        print(json.dumps({"note": note, "matches": matches}, ensure_ascii=False))
    else:
        print(found["text"])
    return 0 if matches else 1


def _pretty(payload: dict[str, object]) -> str:
    return json.dumps(payload, ensure_ascii=False)


def _root(explicit: Path | None, *, demo: bool) -> Path:
    if explicit is not None:
        return explicit.resolve()
    if demo:
        return (Path.cwd() / "demo-site").resolve()
    return Path.cwd().resolve()
