# netcongestie-nl

A normalized, refreshable dataset of Dutch electricity grid congestion, built only from public sources that allow reuse, with a static JSON API and a map.

[![CI](https://github.com/zkalinin41-png/netcongestie-nl/actions/workflows/ci.yml/badge.svg)](https://github.com/zkalinin41-png/netcongestie-nl/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-2f6f4e)](LICENSE)
[![data snapshot](https://img.shields.io/badge/data_snapshot-2026--12--04-2f6f4e)](docs/api/meta.json)

![Map of postcode4 congestion on 2026-12-04](docs/assets/map.png)

The picture above is the map built from the 2026-12-04 snapshot (offtake / afname). Dots are postcode4 areas. Red means the source colour code is 3.

## Quickstart

```bash
pip install -e ".[dev]"
netcongestie --demo
```

`--demo` does not use the network. It reads recorded excerpts of real responses from 2026-12-04 and writes a small site in `./demo-site/`. Open `demo-site/index.html`. The banner says it is a partial snapshot, not the national file.

To refresh the full dataset (needs network, no API key):

```bash
netcongestie fetch
netcongestie diff
netcongestie build
```

`fetch` writes `data/snapshots/` only when the normalized content changed. `diff` appends `data/changes.jsonl`. `build` writes `docs/`.

## How it works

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

Files under `docs/api/`:

| File | What it is |
| --- | --- |
| `latest.json` | Full normalized snapshot, plus sources and licences |
| `meta.json` | Counts, warnings, and the file index |
| `map.json` | Compact points for the map |
| `operators/<slug>.json` | The same records for one operator string, as published |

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

Supply-area records from `voedingsgebieden.csv` have `status_code: null`. That file publishes megawatts and queue sizes, not a colour. `capacity_mw` is the source column `aanwezige_transportcapaciteit_*`.

## Data sources

Details, row counts, and the sources that were rejected are in [docs/SOURCES.md](docs/SOURCES.md).

| Source | Role | Licence | Attribution |
| --- | --- | --- | --- |
| Energie Dataportaal, `congestie_pc6.csv` and `voedingsgebieden.csv` | Congestion colours, operators, queues, megawatts | Open-environment terms, 17 April 2025. Copying and reuse are allowed with the attribution sentence. | gezamenlijke netbeheerders 2026. De gezamenlijke regionale netbeheerders behouden hun intellectuele eigendomsrechten (zoals het databankenrecht). |
| CBS Postcode4 2024 via PDOK | Dot position only | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Centraal Bureau voor de Statistiek (CBS). CBS Postcode4 statistieken 2024 via PDOK. |

The basemap is OpenStreetMap, drawn with Leaflet 1.9.4 (BSD-2-Clause), which is vendored. No API key.

Operators in the 2026-12-04 postcode file: Liander, Enexis, Stedin, Westland, Coteq, Rendo. A few supply areas are published as `Coteq, Enexis` or `Enexis, Rendo`. Those strings are kept as published. The same supply area can carry a different operator string in the two files. This project does not merge them.

The figures are indicative. They are not a formal confirmation of transport capacity.

## Limitations

- This is not an official service of a grid operator or of the ACM. Check with your netbeheerder before a connection decision.
- Granularity here is postcode4 (worst published PC6 colour) and supply area. The source postcode file is PC6 and is about 47 MB, so it is not stored in git.
- A postcode4 can mix colours. Read `status_counts` before you treat the dot as uniform.
- 14 postcode4 values in this snapshot have no CBS 2024 polygon, so they are in the JSON and not on the map.
- 36 Stedin rows in the postcode file have an empty postcode and colour -1. They are kept under ids starting with `pc6-nogeocode:`.
- The national map is a snapshot. Enexis describes that map as updated on the first Friday of the month, with congestion announcements published more often. This repository checks daily, but the upstream file may not change daily.
- TenneT's own high-voltage files are public on the same download endpoint and are not included. TenneT is not named in the regional operators' reuse terms. See SOURCES.
- Supply areas have no official polygon in the files we ship, so they are not drawn.
- Megawatt numbers are rounded to 6 decimal places.

## Roadmap

- TenneT congestion areas, once a reuse statement that names TenneT is public.
- The ACM congestion workbook, once the publication states a licence.
- A machine-readable Liander congestion file. The data.overheid.nl record is CC BY 4.0 but only links to HTML, and it was last updated in 2022.
- Enexis and Stedin congestion extracts, if they publish a bulk file instead of a form or a mailbox.
- Supply-area polygons from a source with a clear licence.
- Optional PC6 output outside git, for people who need the full postcode file locally.

## Pages

The scheduled workflow `.github/workflows/update.yml` fetches, commits when the normalized data changed, and deploys GitHub Pages with `configure-pages` (`enablement: true`), `upload-pages-artifact`, and `deploy-pages`. It uses `GITHUB_TOKEN` only.

If the first deploy reports that Pages is not enabled, open the repository settings, choose Pages, and set the source to GitHub Actions. No custom domain and no secret are required. The site is then `https://zkalinin41-png.github.io/netcongestie-nl/`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Software in this repository is MIT. The data keeps the licence of its source. Do not add a dataset you did not fetch, and do not add one whose reuse terms are unclear.

## Nederlands

Een genormaliseerde dataset van netcongestie (transportschaarste) op het Nederlandse elektriciteitsnet. Alles komt uit openbare bronnen waarvan hergebruik is toegestaan. Er is een statische JSON-API, een kaart, en een wijzigingslog.

De kaart hierboven toont afname op 2026-12-04. Elke stip is een postcode4-gebied. Rood is kleurcode 3 uit het bronbestand.

### Snel starten

```bash
pip install -e ".[dev]"
netcongestie --demo
```

`--demo` werkt zonder netwerk. Het gebruikt opgenomen fragmenten van echte antwoorden van 2026-12-04 en schrijft `./demo-site/`. Dat is uitdrukkelijk een deel van de data, niet het landelijke bestand.

De volledige set ververs je met `netcongestie fetch`, `netcongestie diff` en `netcongestie build`. Er is geen API-sleutel nodig.

### Hoe het werkt

Er is één fetcher per bron. Die leveren rijen aan een normalizer. Elke record heeft een gebied (postcode4 of voedingsgebied), een netbeheerder, een richting (`offtake` / afname of `feed_in` / invoeding), een status, een bron-URL, een ophaalmoment en een licentie.

PC6-rijen worden samengevoegd tot postcode4. De kleur is de hoogste code in die groep. Code -1 telt niet mee als er een andere code is. `status_counts` laat de onderliggende verdeling zien. Dat is een keuze van dit project, geen nieuwe meting van de netbeheerder.

### Bronnen

| Bron | Rol | Licentie |
| --- | --- | --- |
| Energie Dataportaal, `congestie_pc6.csv` en `voedingsgebieden.csv` | Kleuren, netbeheerder, wachtrij, megawatt | Gebruiksvoorwaarden open omgeving, 17 april 2025. Kopiëren en hergebruik mag met bronvermelding. |
| CBS Postcode4 2024 via PDOK | Alleen de positie van de stip | CC BY 4.0 |

Bronvermelding die de voorwaarden vragen: gezamenlijke netbeheerders 2026. De gezamenlijke regionale netbeheerders behouden hun intellectuele eigendomsrechten (zoals het databankenrecht).

Voor de stippen: Centraal Bureau voor de Statistiek (CBS). CBS Postcode4 statistieken 2024 via PDOK. CC BY 4.0.

De cijfers zijn indicatief. U kunt er geen recht op transportcapaciteit aan ontlenen. Neem bij een concreet plan contact op met uw netbeheerder.

Meer detail, inclusief bronnen die we hebben bekeken maar niet opnemen, staat in [docs/SOURCES.md](docs/SOURCES.md).

### Beperkingen

- Dit is geen officiële dienst van een netbeheerder of van de ACM.
- Het detail is postcode4 en voedingsgebied, niet elke PC6. Het ruwe PC6-bestand is ongeveer 47 MB en staat niet in git.
- Binnen één postcode4 kunnen kleuren verschillen.
- 14 postcode4-waarden hebben geen CBS-polygoon voor 2024 en staan daardoor niet op de kaart.
- 36 Stedin-rijen hebben een lege postcode en kleur -1. Die blijven bewaard.
- De landelijke kaart is een momentopname. Enexis beschrijft een update op de eerste vrijdag van de maand. Dit project kijkt dagelijks, maar de bron hoeft niet elke dag te wijzigen.
- De TenneT-bestanden op hetzelfde downloadadres zitten er niet bij. TenneT staat niet in de hergebruiktekst van de regionale netbeheerders.
- Voedingsgebieden hebben in deze bronnen geen vlak, dus die tekenen we niet.

### Vervolg

TenneT en de ACM-spreadsheet zodra daar een duidelijke hergebruiklicentie bij staat. Een machine-leesbaar congestiebestand van Liander, Enexis of Stedin zodra dat zonder formulier of mailbox te downloaden is. Vlakken van voedingsgebieden uit een bron met een duidelijke licentie.

### Meedoen

Zie [CONTRIBUTING.md](CONTRIBUTING.md). De software is MIT. De data houdt de licentie van de bron. Voeg geen cijfers toe die u niet zelf hebt opgehaald.
