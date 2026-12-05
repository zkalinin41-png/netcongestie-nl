"""Regional grid-operator capacity map published on the Energie Dataportaal.

The open-environment terms (last changed 17 April 2025) say data products on
the open part of the portal may be copied, distributed, passed on, or reused
when the attribution sentence is kept. TenneT is not one of the named grid
operators in those terms, so this fetcher does not publish the TenneT files.
"""

from __future__ import annotations

from netcongestie.fetchers.http import FetchError, read_url
from netcongestie.models import FetchContext, FetchResult
from netcongestie.parsing import parse_postcodes, parse_supply_areas
from netcongestie.resources import package_path

SOURCE_ID = "capaciteitskaart"
PC6_URL = "https://data.partnersinenergie.nl/api/download/congestie_pc6.csv"
AREA_URL = "https://data.partnersinenergie.nl/api/download/voedingsgebieden.csv"
LICENSE = "Energie Dataportaal open-omgeving gebruiksvoorwaarden (2025-04-17)"
LICENSE_URL = "https://data.partnersinenergie.nl/support/juridisch/algemene-gebruiksvoorwaarden/"
ATTRIBUTION = (
    "gezamenlijke netbeheerders 2026. "
    "De gezamenlijke regionale netbeheerders behouden hun intellectuele eigendomsrechten "
    "(zoals het databankenrecht)."
)
TITLE = "Landelijke capaciteitskaart elektriciteitsnet (regionale netbeheerders)"


class CapaciteitskaartFetcher:
    source_id = SOURCE_ID

    def fetch(self, ctx: FetchContext) -> FetchResult:
        if ctx.demo:
            pc6_path = package_path("fixtures", "congestie_pc6_excerpt.csv")
            pc6_text = pc6_path.read_text(encoding="utf-8")
            area_text = package_path("fixtures", "voedingsgebieden_excerpt.csv").read_text(
                encoding="utf-8"
            )
        else:
            print(f"Fetching {PC6_URL}")
            pc6_text = _decode(read_url(PC6_URL), PC6_URL)
            print(f"Fetching {AREA_URL}")
            area_text = _decode(read_url(AREA_URL), AREA_URL)
        postcodes, pc6_warnings = parse_postcodes(pc6_text)
        areas, area_warnings = parse_supply_areas(area_text)
        if not postcodes:
            raise FetchError("Capacity-map postcode file contained no usable rows.")
        print(f"Parsed {len(postcodes)} postcode rows and {len(areas)} supply areas.")
        return FetchResult(
            source_id=self.source_id,
            warnings=pc6_warnings + area_warnings,
            postcodes=postcodes,
            supply_areas=areas,
        )


def _decode(payload: bytes, url: str) -> str:
    if not payload:
        raise FetchError(f"Empty response from {url}.")
    try:
        return payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise FetchError(f"Response from {url} is not valid UTF-8.") from exc
