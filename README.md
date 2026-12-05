# netcongestie-nl

A normalized, refreshable dataset of Dutch electricity grid congestion, built only from public sources that allow reuse, with a static JSON API, a map, and a small client for scripts and AI agents.

[![CI](https://github.com/zkalinin41-png/netcongestie-nl/actions/workflows/ci.yml/badge.svg)](https://github.com/zkalinin41-png/netcongestie-nl/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-2f6f4e)](LICENSE)
[![data snapshot](https://img.shields.io/badge/data_snapshot-2026--12--04-2f6f4e)](docs/api/meta.json)

![Map with a postcode search for 7471](docs/images/ui-map.png)

The picture is the site built from the 2026-12-04 snapshot, with postcode 7471 in the search box (offtake / afname). Dots are postcode4 areas. Red means the source colour code is 3.

![Area details for 7471, including the colour history chart](docs/images/ui-area.png)

## Quickstart

Python 3.11 or newer.

```bash
git clone https://github.com/zkalinin41-png/netcongestie-nl.git
cd netcongestie-nl
python3 -m pip install -e . && python3 -m netcongestie --demo
```

`--demo` does not use the network. It reads recorded excerpts of real responses from 2026-12-04 and writes a small site in `./demo-site/`. Open `demo-site/index.html`. The banner says it is a partial snapshot, not the national file.

To refresh the full dataset (needs network, no API key):

```bash
netcongestie fetch
netcongestie diff
netcongestie build
```

`fetch` writes `data/snapshots/` only when the normalized content changed. `diff` appends `data/changes.jsonl`. `build` writes `docs/`.

The map UI lives in `web/`. `npm run build` there writes the static files the Python package copies. You do not need Node to run `--demo` after a clone, because the built site is already in the repository.

## Lookup, history, and a grounded answer

From the 2026-12-04 snapshot, on this machine:

```text
$ netcongestie lookup 7471
7471  Coteq  feed_in  yellow (1)  Hof van Twente, Overijssel  GO - Goor
7471  Coteq  offtake  yellow (1)  Hof van Twente, Overijssel  GO - Goor
7471  Enexis  feed_in  red (3)  Hof van Twente, Overijssel  GO Goor
7471  Enexis  offtake  orange (2)  Hof van Twente, Overijssel  GO Goor

$ netcongestie ask 7471AB --mw 2
Postcode 7471AB is postcode4 7471. Requested 2 MW offtake. Coteq: yellow (1), so the published colour reads as limited. Enexis: orange (2), so the published colour reads as constrained. This is indicative, not a confirmation of transport capacity.

$ netcongestie history 7471
Colour history since 2026-12-04T15:48:25Z.
pc4:7471:Coteq:feed_in
  No colour change recorded.
pc4:7471:Coteq:offtake
  No colour change recorded.
pc4:7471:Enexis:feed_in
  No colour change recorded.
pc4:7471:Enexis:offtake
  No colour change recorded.
```

A PC6 such as `7471 AB` uses the postcode4 rollup: the highest published PC6 colour, not a measurement of one address. The same search is on the site, including `?q=7471`. An address that is not a postcode is sent to PDOK Locatieserver when you are online. `lookup --geocode` does that from the CLI. Batch screening is `netcongestie screen postcodes.csv`.

`netcongestie history` reads `data/changes.jsonl`. The site has a Changes tab for the current month. This snapshot is the first one, so there is no colour change to show yet. Later diffs record every status change, not only an 80-row sample.

## Alerts

No account and no paid service.

- Atom: `alerts.xml` on the site
- JSON Feed: `api/alerts.json`
- One JSON feed per operator: `api/feeds/operators/<slug>.json`
- One JSON feed per postcode4: `api/feeds/postcodes/<pc4>.json`
- The daily workflow opens a GitHub issue when a colour changed. It uses `GITHUB_TOKEN` only.
- Set the repository variable `ALERT_WEBHOOK_URL` if you want the same JSON POSTed somewhere. Nothing is stored in the repo. If the variable is empty, the step does nothing.

## Grades, exports, and the supply-area queue

This grade is not an official score. For each postcode4 and operator, the offtake colour is weighted transparent 0, yellow 1, orange 2, red 3. No-information rows are left out. The mean of those weights is graded A below 0.50, B below 1.25, C below 1.75, D below 2.25, E below 2.75, and F from 2.75. A province mean is taken over its postcode areas, not over its municipalities, so a small municipality does not count as much as a large one.

Queue size in MW, the number of requests, published capacity, and the expected relief year come from `voedingsgebieden.csv`. They are per supply area. A postcode dot shows them only when the area name contains that supply-area code (`GO - Goor`, `BL Beilen`). Where the name has no code, the figures stay on the supply-area table and are not guessed.

Exports: `api/export.geojson` and `api/export.csv`, or `netcongestie export --format geojson`.

## MCP and the Python client

```python
from pathlib import Path
from netcongestie.client import CongestionData

data = CongestionData.load(Path("."))
print(data.grid_room("7471AB", mw=2, direction="offtake")["summary"])
```

`netcongestie mcp` speaks MCP on stdin (Content-Length framing). Tools: `lookup_area`, `grid_room`, `area_history`, `aggregates`, `screen_postcodes`. Answers quote the snapshot and the caveats above. They do not say a connection is available.

## The site

React, Tailwind, and the shadcn pattern (Radix, `cmdk`, cards, tabs, a sheet for the area, a command palette on Ctrl K). MapLibre draws the dots on OpenStreetMap raster tiles. No API key and no backend. NL/EN, a dark mode toggle, and an embed:

```html
<iframe src="https://zkalinin41-png.github.io/netcongestie-nl/?embed=1" title="Netcongestie NL" width="100%" height="480" style="border:0"></iframe>
```

![Dark mode](docs/images/ui-dark.png)

![Mobile layout](docs/images/ui-mobile.png)

## How the data is built

```mermaid
flowchart LR
  pc6["congestie_pc6.csv"] --> fetch["fetchers"]
  areas["voedingsgebieden.csv"] --> fetch
  pdok["PDOK postcode4"] --> fetch
  fetch --> norm["normalizer"]
  norm --> snap["data/snapshots"]
  snap --> diff["data/changes.jsonl"]
  snap --> api["docs/api"]
  api --> map["map on GitHub Pages"]
```

One module per source implements the same `fetch(context)` method. The normalizer emits one record per area, operator, and direction. Directions are `offtake` (`afname`) and `feed_in` (`invoeding`). The postcode file calls feed-in `opwek`. Supply-area rows call it `invoeding`. Both become `feed_in`.

Postcode6 rows are rolled up to postcode4. The stored colour is the highest code among those rows. Code -1 (no information) is ignored when any other code exists. `status_counts` keeps the original mix. That rollup is a choice of this project. It is not a new measurement from the grid operators.

## API

The stable contract is [docs/api.md](docs/api.md), published at `https://zkalinin41-png.github.io/netcongestie-nl/api/v1/`. A map link is `/#area=` plus the percent-encoded area id, for example `/#area=pc4%3A7471%3ACoteq`. Pin the `v1.0.0` tag.

Files under `docs/api/`:

| File | What it is |
| --- | --- |
| `latest.json` | Full normalized snapshot, plus sources and licences |
| `meta.json` | Counts, warnings, and the file index |
| `map.json` | Compact points for the map |
| `history.json` | Colour changes from `data/changes.jsonl` |
| `aggregates.json` | Municipality and province grades |
| `supply.json` | Queue, requests, capacity, relief year |
| `export.geojson` / `export.csv` | Downloads |
| `alerts.json` | JSON Feed of colour changes |
| `operators/<slug>.json` | Records for one operator string, as published |

The 2026-12-04 snapshot has 9,764 records: 8,480 postcode4 direction rows and 1,284 supply-area rows. 4,226 postcode4 areas have a map coordinate.

A real record from that snapshot, postcode 7471, operator Coteq, offtake:

```json
{
  "id": "pc4:7471:Coteq:offtake",
  "area_type": "postcode4",
  "area_id": "7471",
  "area_name": "GO - Goor",
  "operator": "Coteq",
  "direction": "offtake",
  "direction_nl": "afname",
  "status_code": 1,
  "status": "yellow",
  "status_label_nl": "Geel",
  "source": "capaciteitskaart",
  "retrieved_at": "2026-12-04T15:48:25Z",
  "source_url": "https://data.partnersinenergie.nl/api/download/congestie_pc6.csv",
  "license": "Energie Dataportaal open-omgeving gebruiksvoorwaarden (2025-04-17)",
  "license_url": "https://data.partnersinenergie.nl/support/juridisch/algemene-gebruiksvoorwaarden/",
  "pc6_count": 328,
  "status_counts": {"1": 328},
  "municipality": "Hof van Twente",
  "province": "Overijssel",
  "lat": 52.23576,
  "lon": 6.58757,
  "geometry_source": "pdok_cbs_postcode4",
  "geometry_license": "CC-BY-4.0"
}
```

`status_code` is the colour in the source file:

| Code | `status` | Label in the source documentation |
| --- | --- | --- |
| -1 | `no_information` | Geen beschikbare informatie |
| 0 | `transparent` | Transparant |
| 1 | `yellow` | Geel |
| 2 | `orange` | Oranje |
| 3 | `red` | Rood |

Supply-area records from `voedingsgebieden.csv` have `status_code: null`. That file publishes megawatts and queue sizes, not a colour. `capacity_mw` is the source column `aanwezige_transportcapaciteit_*`. `queue_mw` is `wachtrij_*`. `queue_requests` is `unieke_verzoeken_*`. `expected_year_resolved` is `jaartal_opgelost_*`.

## Data sources

Details, row counts, and the sources that were rejected are in [docs/SOURCES.md](docs/SOURCES.md).

| Source | Role | Licence | Attribution |
| --- | --- | --- | --- |
| Energie Dataportaal, `congestie_pc6.csv` and `voedingsgebieden.csv` | Congestion colours, operators, queues, megawatts | Open-environment terms, 17 April 2025. Copying and reuse are allowed with the attribution sentence. | gezamenlijke netbeheerders 2026. De gezamenlijke regionale netbeheerders behouden hun intellectuele eigendomsrechten (zoals het databankenrecht). |
| CBS Postcode4 2024 via PDOK | Dot position only | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Centraal Bureau voor de Statistiek (CBS). CBS Postcode4 statistieken 2024 via PDOK. |
| PDOK Locatieserver | Live address and postcode search only. Nothing from it is stored in git. | Public PDOK service, no API key, CORS open. The hits are from the BAG. | Basisregistratie Adressen en Gebouwen (BAG), Kadaster, via PDOK Locatieserver. |

The basemap is OpenStreetMap, drawn with MapLibre. Leaflet 1.9.4 was used by the previous page and is no longer shipped. No API key.

Operators in the 2026-12-04 postcode file: Liander, Enexis, Stedin, Westland, Coteq, Rendo. A few supply areas are published as `Coteq, Enexis` or `Enexis, Rendo`. Those strings are kept as published.

The figures are indicative. They are not a formal confirmation of transport capacity.

## Limitations

- This is not an official service of a grid operator or of the ACM. Check with your netbeheerder before a connection decision.
- Granularity here is postcode4 (worst published PC6 colour) and supply area. The source postcode file is PC6 and is about 47 MB, so it is not stored in git. A PC6 search does not reveal a separate colour for those two letters.
- A postcode4 can mix colours. Read `status_counts` before you treat the dot as uniform.
- 14 postcode4 values in this snapshot have no CBS 2024 polygon, so they are in the JSON and not on the map.
- 36 Stedin rows in the postcode file have an empty postcode and colour -1. They are kept under ids starting with `pc6-nogeocode:`.
- The national map is a snapshot. Enexis describes that map as updated on the first Friday of the month, with congestion announcements published more often. This repository checks daily, but the upstream file may not change daily.
- TenneT's high-voltage files are public on the same download endpoint and are not included. On 2026-12-05 the open-environment terms still name only Liander, Stedin, Enexis, Westland, Rendo, and Coteq. TenneT is not in that list, so reuse is not established.
- The ACM congestion workbook still states no licence.
- A permits layer from officielebekendmakingen.nl is not included. The search site did not state a licence for a redistributed permits dataset, its SRU explain request returned HTTP 500, and the pages send `X-Frame-Options: SAMEORIGIN`.
- Supply areas have no official polygon in the files we ship, so they are not drawn. Queue numbers are joined to a dot only when the published name contains the supply-area code.
- Megawatt numbers are rounded to 6 decimal places.

## Roadmap

- TenneT congestion areas, once a reuse statement that names TenneT is public.
- The ACM congestion workbook, once the publication states a licence.
- Permits for solar, wind, and batteries, once a primary licence allows storing them.
- A machine-readable Liander congestion file. The data.overheid.nl record is CC BY 4.0 but only links to HTML, and it was last updated in 2022.
- Optional PC6 output outside git, for people who need the full postcode file locally.

## Pages

The scheduled workflow `.github/workflows/update.yml` fetches, commits when the normalized data changed, and deploys GitHub Pages with `configure-pages` (`enablement: true`), `upload-pages-artifact`, and `deploy-pages`. It uses `GITHUB_TOKEN` only.

If the first deploy reports that Pages is not enabled, open the repository settings, choose Pages, and set the source to GitHub Actions. No custom domain and no secret are required. The site is then `https://zkalinin41-png.github.io/netcongestie-nl/`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Software in this repository is MIT. The data keeps the licence of its source. Do not add a dataset you did not fetch, and do not add one whose reuse terms are unclear.

## Nederlands

Een genormaliseerde dataset van netcongestie (transportschaarste) op het Nederlandse elektriciteitsnet. Alles komt uit openbare bronnen waarvan hergebruik is toegestaan.

### Snel starten

```bash
git clone https://github.com/zkalinin41-png/netcongestie-nl.git
cd netcongestie-nl
python3 -m pip install -e . && python3 -m netcongestie --demo
```

`--demo` werkt zonder netwerk. Het gebruikt opgenomen fragmenten van echte antwoorden van 2026-12-04 en schrijft `./demo-site/`.

Zoeken: `netcongestie lookup 7471`. Een PC6 wordt het postcode4-gebied (de hoogste kleur, niet het adres). Geschiedenis: `netcongestie history 7471`, uit `data/changes.jsonl`. Een vraag over megawatt: `netcongestie ask 7471AB --mw 2`. Het antwoord is indicatief en geen aansluitoffer.

De kaart heeft zoeken, een NL/EN-schakelaar, een donkere weergave, en `?embed=1` om in te sluiten. Kleurwijzigingen staan in de Atom-feed `alerts.xml`.

Bronvermelding: gezamenlijke netbeheerders 2026. Voor de stippen: CBS via PDOK, CC BY 4.0. Adressen, alleen live: BAG, Kadaster, via PDOK Locatieserver.

TenneT en de ACM-spreadsheet blijven buiten de set zolang de hergebruiklicentie niet duidelijk is. Hetzelfde geldt voor vergunningen van officielebekendmakingen.nl.

Meer detail staat in [docs/SOURCES.md](docs/SOURCES.md).
