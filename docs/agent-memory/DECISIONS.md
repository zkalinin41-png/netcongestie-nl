# Decisions

## D1 Static files only

No server and no paid service. GitHub Pages serves `docs/`.

## D2 This repo stands alone

It does not import, call, or wait on any other project. Consumers read `/api/v1/`.

## D3 API v1 is the pin

Area ids are `pc4:{pc4}:{operator}` and `supply:{id}:{year}:{operator}`. One JSON file per area. Required fields are in `api-v1.schema.json`. Breaks wait for a new version path.

## D4 PC6 is a rollup

Search and the API answer a PC6 with the postcode4's highest published colour. That is not a measurement of the two letters.

## D5 Queue figures stay attached to supply areas

Megawatts, request counts, and relief year are copied onto a postcode only when the published name contains that supply-area code.

## D6 Grades are not official

The A to F mean is documented in the README and `aggregates.json`. It is not an operator or ACM score.

## D7 Sources without a reuse licence stay out

Checked 2026-12-05: TenneT is not named in the regional operators' terms. The ACM workbook states no licence. officielebekendmakingen.nl did not allow a redistributed permits layer.

## D9 The map follows a neutral product UI

Dark surfaces, hairline borders, and Inter. No third-party name or logo. Light mode uses the same layout. The basemap switches with the theme. Red is the worst congestion colour.

## D8 Deploy the committed site on push

The daily job refreshes data. `pages.yml` publishes `docs/` on push so the map and API do not wait for the next schedule.
