"""Live address and postcode lookup on PDOK Locatieserver.

The service needs no API key and sends Access-Control-Allow-Origin: *.
Results come from the BAG (Kadaster) and are not stored in this repository.
"""

from __future__ import annotations

from urllib.parse import urlencode

from netcongestie.fetchers.http import FetchError, read_url
from netcongestie.resources import load_json_bytes
from netcongestie.textutil import as_str, classify_query

LOCATIE_URL = "https://api.pdok.nl/bzk/locatieserver/search/v3_1/free"
ATTRIBUTION = "Basisregistratie Adressen en Gebouwen (BAG), Kadaster, via PDOK Locatieserver."


class GeocodeHit:
    def __init__(self, label: str, postcode: str, municipality: str, province: str) -> None:
        self.label = label
        self.postcode = postcode
        self.municipality = municipality
        self.province = province


def geocode_address(query: str) -> GeocodeHit:
    text = query.strip()
    if len(text) < 3:
        raise FetchError("Address search needs at least 3 characters.")
    url = LOCATIE_URL + "?" + urlencode({"q": text, "rows": "1"})
    payload = load_json_bytes(read_url(url, timeout=30), source="PDOK Locatieserver")
    if not isinstance(payload, dict):
        raise FetchError("PDOK Locatieserver did not return a JSON object.")
    response = payload.get("response")
    docs = response.get("docs") if isinstance(response, dict) else None
    if not isinstance(docs, list) or not docs or not isinstance(docs[0], dict):
        raise FetchError(f"PDOK Locatieserver has no hit for {text!r}.")
    doc = docs[0]
    postcode = as_str(doc.get("postcode"))
    if postcode is None:
        raise FetchError(f"PDOK Locatieserver hit for {text!r} has no postcode.")
    kind, _key = classify_query(postcode)
    if kind == "text":
        raise FetchError(
            f"PDOK Locatieserver returned a postcode that is not a PC4 or PC6: {postcode}."
        )
    label = as_str(doc.get("weergavenaam")) or postcode
    return GeocodeHit(
        label=label,
        postcode=postcode,
        municipality=as_str(doc.get("gemeentenaam")) or "",
        province=as_str(doc.get("provincienaam")) or "",
    )


def geocode_postcode(query: str) -> str:
    """Return the PC6 or PC4 string PDOK matched. Used by batch screening."""

    return geocode_address(query).postcode
