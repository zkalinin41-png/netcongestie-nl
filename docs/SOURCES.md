# Sources checked on 2026-12-04

This note records what was actually fetched from the cloud VM, and why v0.1
ships two sources. Nothing in the dataset is filled in by hand.

## Shipped

### 1. Landelijke capaciteitskaart, regional operators

Publisher: the regional grid operators, through the Energie Dataportaal
(Partners in Energie / EDSN).

| Item | Value |
| --- | --- |
| Postcode file | `https://data.partnersinenergie.nl/api/download/congestie_pc6.csv` |
| Supply-area file | `https://data.partnersinenergie.nl/api/download/voedingsgebieden.csv` |
| Column guide | `https://data.partnersinenergie.nl/api/download/brondata_documentatie.txt` (version 2.0, 2024-11-20) |
| Terms | `https://data.partnersinenergie.nl/support/juridisch/algemene-gebruiksvoorwaarden/` |
| Terms date on the page | Laatste wijziging: 17 april 2025 |
| Retrieved | 2026-12-04 |

The same bytes are also linked from `https://capaciteitskaart.netbeheernederland.nl/api/download/`.
Python `urllib` follows the short-lived S3 redirect and gets HTTP 200.
`curl -I -L` can get HTTP 403 from S3 because it forwards headers the signed
URL does not expect. The fetcher uses a plain GET.

Verified file facts from the 2026-12-04 download:

- `congestie_pc6.csv`: 47,342,001 bytes, 466,222 data rows, 4,084 distinct postcode4 values.
- 36 of those rows (all `RNB_postcode` = Stedin, colour -1) have an empty `postcode` and a `voedingsgebied_id`. They are stored, not dropped. The id looks like `pc6-nogeocode:<voedingsgebied_id>:Stedin:<direction>`.
- Colour codes in `afname`: -1 = 36, 0 = 83,200, 1 = 73,754, 2 = 37,698, 3 = 271,534.
- Colour codes in `opwek`: -1 = 36, 0 = 223,149, 1 = 87,494, 2 = 95,628, 3 = 59,915.
- `RNB_postcode` values: Liander 179,710, Enexis 160,836, Stedin 117,134, Westland 3,351, Coteq 3,270, Rendo 1,921.
- `voedingsgebieden.csv`: 87,778 bytes, 606 rows, every `jaar` value was 2026.
- Supply-area `RNB` values: Stedin 244, Liander 241, Enexis 113, `Coteq, Enexis` 4, Westland 2, `Enexis, Rendo` 2. Province was empty on 38 rows.

The documentation file defines the colour codes as -1 no information, 0 transparent, 1 yellow, 2 orange, 3 red. This project stores that code. It does not recompute a status from the megawatt columns.

Reuse: the terms say data products on the open environment may be copied, distributed, passed on, or reused if the attribution is kept. The required sentence for a joint product is: "gezamenlijke netbeheerders" plus the publication year, and "de gezamenlijke regionale netbeheerders behouden hun intellectuele eigendomsrechten (zoals het databankenrecht)". The publication year used here is 2026. The same page says the products are compiled with care, that no rights can be derived from them, and that use is at your own risk.

The terms also say that offering links to the Energie Dataportaal or to the operators' own websites needs prior written permission. This repository still records the source URL on every record, because a figure without a URL cannot be checked. The attribution sentence is stored with the dataset. If that linking sentence is a problem for your use, read the terms and contact the central data desk before you rely on this mirror.

TenneT is not in the list of netbeheerders in those terms (`Liander N.V.`, `Stedin Netbeheer B.V.`, `Enexis Netbeheer B.V.`, `Westland Infra Netbeheer B.V.`, `N.V. RENDO`, `Coteq Netbeheer B.V.`). The postcode file's `tennet_id` column is therefore not copied into the normalized records.

Operator strings are kept as published. A postcode can say `Coteq` while the supply-area row for the same id says `Coteq, Enexis`. Both are stored. They are not merged.

### 2. CBS Postcode4 geometry via PDOK

Used only to put a dot on the map. Not a congestion measurement.

| Item | Value |
| --- | --- |
| OGC API | `https://api.pdok.nl/cbs/postcode4/ogc/v1` |
| Items | `https://api.pdok.nl/cbs/postcode4/ogc/v1/collections/postcode4/items` |
| Licence stated on that landing page | CC BY 4.0 |
| Licence URL | `https://creativecommons.org/licenses/by/4.0/` |
| Year filter | `jaarcode=2024` |
| Retrieved | 2026-12-04 |

A sample feature (postcode 1184) came back as a GeoJSON `MultiPolygon` in WGS84, first coordinate about longitude 4.893, latitude 52.298. The map anchor is the centroid of the largest exterior ring, rounded to 5 decimals. Holes are ignored. It is not a substation coordinate.

The derived centroid cache is `data/reference/pc4_centroids.json`. It also remembers postcode4 values that the 2024 layer does not contain, so a daily run does not ask PDOK for those again.

### 3. PDOK Locatieserver, queried live and not stored

Used only when someone searches an address. Postcode colours do not come from here.

| Item | Value |
| --- | --- |
| Endpoint | `https://api.pdok.nl/bzk/locatieserver/search/v3_1/free` |
| Key | None |
| CORS | `Access-Control-Allow-Origin: *` on 2026-12-05 |
| Hits | BAG (Kadaster): postcode, place name, municipality, province |
| Stored in git | No |

Attribute: Basisregistratie Adressen en Gebouwen (BAG), Kadaster, via PDOK Locatieserver. Confirm the current BAG terms on pdok.nl before you copy a bulk extract. This project does not copy one.

## Checked and not shipped

| Source | What happened | Why it is not in v0.1 |
| --- | --- | --- |
| TenneT files on the same download API (`tennetcongestie.csv`, 17,583 bytes, 272 rows; `tennetgebieden.csv`, 5,942 bytes, 23 rows) | Download works without an account. Rechecked 2026-12-05: the open-environment terms still name only Liander, Stedin, Enexis, Westland, Rendo, and Coteq. | TenneT is not a party named in those terms, so reuse is not established. |
| officielebekendmakingen.nl permits | The search site answers, rate-limits, and sends `X-Frame-Options: SAMEORIGIN`. An SRU explain request returned HTTP 500 on 2026-12-05. | No licence statement was found that allows a redistributed solar, wind, or battery permits layer. |
| Liander "Transportschaarste" on data.overheid.nl | Catalog record `transportschaarste-beschikbare-capaciteit-elektriciteitsnet`, licence CC BY 4.0, updated 2022-12-12. | The only resources are HTML pages, not a file of areas. |
| Liander open-data disclaimer | `https://www.liander.nl/over-ons/open-data/disclaimer` allows copying with attribution for that site. | No current machine-readable congestion extract was found there. Outage and consumption sets are a different subject. |
| Enexis open data | `https://www.enexis.nl/over-ons/waar-staan-wij-voor/open-data` | The congestion-management profile is sent by email after a form. Consumption data is not congestion status. |
| Stedin open data | `https://www.stedin.net/zakelijk/open-data` | Published sets are cable location and consumption. The congestion checker is a postcode form, not a bulk file. |
| ACM congestion spreadsheet | `https://www.acm.nl/nl/publicaties/publicatie-digitale-gegevens-netbeheerders-over-congestiegebieden` | The page publishes an xlsx and invites reuse by flexibility providers, but it states no licence. |
| data.overheid.nl search | CKAN `package_search` on 2026-12-04 | No second downloadable congestion file with an open licence turned up. Matches for "netcongestie" were unrelated CBS building tables. |
| Provinciale ArcGIS layers and Esri copies of the capacity map | Several feature services exist. | They republish operator data. A clear reuse licence for those copies was not found, so the upstream portal files are used instead. |

## Aggregation choices

These are choices of this project, not new measurements:

- Postcode6 rows are grouped by postcode4 and `RNB_postcode`.
- For each direction, the stored code is the highest of -1, 0, 1, 2, 3. Code -1 is ignored when any other code is present.
- `status_counts` keeps the underlying code counts so the rollup can be checked.
- Supply areas are not given a colour, because `voedingsgebieden.csv` does not publish one.
- Megawatt figures are parsed from decimal commas and rounded to 6 decimal places when written as JSON.
- The raw 47 MB postcode file is not committed. The normalized snapshot is.
