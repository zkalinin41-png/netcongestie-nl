# Work log

Rolling notes, newest first. Older notes live in `archive/` and are not loaded unless asked.

## 2026-12-05 UI redesign

The map is dark-first with a left list, the map as the canvas, and area detail in a right panel. Dutch covers the data tab and the grade text. Search waits for sharp tiles. Status red is the worst colour. Places can be filtered and sorted.

## 2026-12-05 API v1

Published `/api/v1/` so other programs can pin a stable JSON contract: index, meta (licences, attribution, operators), one area file, postcode index, and recent changes. Map links use `#area=` plus the encoded area id. Schema and contract tests ship with tag `v1.0.0`.

Next: confirm Pages serves `/api/v1/index.json` after the merge.

## 2026-12-05 Pages deploy

The live site was still the old Leaflet page. Workflow dispatch returned HTTP 403. `#2` publishes the committed `docs/` on every push to `main`.

## 2026-12-05 Map, search, and alerts

`#1` added lookup, PC6-as-PC4 search, history, Atom and JSON feeds, grades, exports, screening, an MCP server, and the React map. Demo stays offline. GitHub homepage and topics could not be set (HTTP 403).

## Open

- TenneT, ACM workbook, and permits remain out: no reusable primary licence.
- Homepage and topics are still empty.
- Colour history is empty until a second snapshot differs.
