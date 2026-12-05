# Contributing

Thanks for looking. The useful way to help is to add a source that is public, machine-readable, and clearly reusable, or to fix a parser against a recorded fixture.

## Rules for data

- Do not invent rows, counts, or licences. If you cannot fetch a file from a public URL, do not add it.
- Every fetcher lives in its own module under `src/netcongestie/fetchers/` and returns a `FetchResult`.
- Record the source URL, the retrieval date, and the licence in `docs/SOURCES.md`.
- If the licence is missing or forbids redistribution, list the source under "Checked and not shipped" instead of parsing it.
- Add a small fixture cut from a real response, and a test that reads that fixture offline.
- Keep the raw national postcode file out of git. Commit the normalized snapshot only when `netcongestie fetch` says the content changed.

## Checks

```bash
python3 -m pip install -e ".[dev]"
python3 -m ruff check .
python3 -m ruff format --check .
python3 -m mypy
python3 -m pytest
cd web && npm ci && npm run build && npx playwright test
```

`netcongestie --demo` must keep working without a network connection. The built site in `src/netcongestie/site` has to match `npm run build`.

## Pull requests

Open a PR against `main`. The CI workflow runs the checks above. The daily update workflow is the one that fetches live data and deploys GitHub Pages. It uses the default `GITHUB_TOKEN` only.
