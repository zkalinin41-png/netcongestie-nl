# API v1

Base URL: `https://zkalinin41-png.github.io/netcongestie-nl/api/v1/`

Pin consumers to the git tag `v1.0.0`. Paths and required fields below stay stable for that tag. This repository does not read or call any other project.

The machine-readable contract is [the JSON Schema](https://zkalinin41-png.github.io/netcongestie-nl/api/v1/schema.json) (`src/netcongestie/schemas/api-v1.schema.json`).

## Endpoints

| File | What it is |
| --- | --- |
| `index.json` | Version, snapshot date, and the endpoint list |
| `meta.json` | Snapshot date, operators, and each source licence, attribution, and URL |
| `postcodes.json` | Postcode4 to the area records that cover it |
| `changes.json` | Newest colour changes, at most 100. Each area file has its own full history |
| `areas/{slug}.json` | One area. Slug is the area id in lowercase with punctuation turned into hyphens |
| `schema.json` | This contract |

An area id is `pc4:{postcode4}:{operator}` or `supply:{id}:{year}:{operator}`. Both directions sit on that one record. `offtake` and `feed_in` include `status`, `status_code`, and, when the supply-area file publishes them, `queue_mw`, `queue_requests`, `relief_year`, and `capacity_mw`. Missing values are JSON null.

## Map link

`https://zkalinin41-png.github.io/netcongestie-nl/#area=` plus the percent-encoded area id.

Example: `https://zkalinin41-png.github.io/netcongestie-nl/#area=pc4%3A7471%3ACoteq`

The same string is `map_url` on the area record. The map opens a postcode4 dot for that id. Supply areas have no dot.

Figures are indicative. They are not a confirmation of transport capacity. Licences stay with `meta.json`.
