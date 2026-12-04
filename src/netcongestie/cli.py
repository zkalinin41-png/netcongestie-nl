"""Command line: fetch, build, diff, and an offline demo."""

from __future__ import annotations

import argparse
from pathlib import Path

from netcongestie import __version__
from netcongestie.fetchers.http import FetchError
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
            "The fixtures are a partial real snapshot, not the full country. "
            "With no command, fetch, diff, and build all run."
        ),
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Output directory. Defaults to the current directory, or ./demo-site with --demo.",
    )
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("fetch", help="Download sources and write a snapshot if content changed.")
    subparsers.add_parser("diff", help="Append data/changes.jsonl when the snapshot is new.")
    subparsers.add_parser("build", help="Write the static JSON API and map.")
    args = parser.parse_args(argv)
    if args.command is None and not args.demo:
        parser.print_help()
        return 2
    root = _root(args.root, demo=args.demo)
    try:
        if args.command is None:
            run_all(root, demo=True)
        elif args.command == "fetch":
            run_fetch(root, demo=args.demo)
        elif args.command == "diff":
            run_diff(root)
        elif args.command == "build":
            run_build(root)
        else:
            parser.print_help()
            return 2
    except (FetchError, FileNotFoundError, OSError, ValueError) as exc:
        print(f"error: {exc}")
        return 1
    return 0


def _root(explicit: Path | None, *, demo: bool) -> Path:
    if explicit is not None:
        return explicit.resolve()
    if demo:
        return (Path.cwd() / "demo-site").resolve()
    return Path.cwd().resolve()
