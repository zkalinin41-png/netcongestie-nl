# netcongestie-nl

Static dataset and map of Dutch electricity grid congestion. Public sources only. No backend, no API key, no dependency on any other project.

After a compaction, read this file and the head of `docs/agent-memory/WORKLOG.md`. Open other files only when the task needs them. Do not auto-load `docs/agent-memory/archive/`.

## Architecture

- Python package in `src/netcongestie/`. Fetch, normalize, snapshot, then build `docs/`.
- `web/` is the React map (Vite, Tailwind). Dark-first, detail is a side panel. `npm run build` writes `src/netcongestie/site/`. The package copies that into the site.
- Published JSON lives in `docs/api/`. The stable contract is `docs/api/v1/` (`src/netcongestie/api_v1.py`).
- `data/snapshots/` and `data/changes.jsonl` are the history. `--demo` uses `src/netcongestie/fixtures/` and must stay offline.
- GitHub Pages serves `docs/` via `.github/workflows/pages.yml` on push to `main`. The daily data job is `update.yml`.

## Conventions

- Python 3.11, ruff line length 100, mypy strict. No em dash and no emoji in repo text.
- Do not invent counts, licences, or rows. PC6 answers are the postcode4 rollup.
- Queue and relief year are shown only when `voedingsgebieden.csv` has them.
- TenneT, the ACM workbook, and bekendmakingen permits stay out until a primary licence allows them.
- v1 field names and paths are frozen. Consumers pin the `v1.0.0` tag.

## Commands

```bash
python3 -m pip install -e ".[dev]"
python3 -m ruff check . && python3 -m ruff format --check .
python3 -m mypy && python3 -m pytest
python3 -m netcongestie --demo
cd web && npm ci && npm run build && npx playwright test
```

Release: merge to `main` on green CI, then `git tag v1.0.0` and push the tag. The schema is `docs/api.md`.

## Links

- `docs/api.md` public API
- `docs/SOURCES.md` licences
- `docs/agent-memory/WORKLOG.md` recent milestones
- `docs/agent-memory/DECISIONS.md` decisions
- `CONTRIBUTING.md` data rules
