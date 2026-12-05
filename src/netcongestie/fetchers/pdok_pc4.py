"""CBS postcode4 geometry from PDOK, used only to place map markers.

License: CC BY 4.0, stated on the OGC API landing page. Centroids are derived
from the published polygons. They are not congestion measurements.
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path

from netcongestie.errors import DataError
from netcongestie.fetchers.http import FetchError, read_url
from netcongestie.geometry import centroid_lon_lat
from netcongestie.models import FetchContext, FetchResult
from netcongestie.resources import load_json_bytes, load_json_text, package_path

SOURCE_ID = "pdok_cbs_postcode4"
COLLECTION_URL = "https://api.pdok.nl/cbs/postcode4/ogc/v1/collections/postcode4/items"
ITEMS_URL = (
    "https://api.pdok.nl/cbs/postcode4/ogc/v1/collections/postcode4/items"
    "?jaarcode=2024&limit=100&f=json"
)
LICENSE = "CC-BY-4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
ATTRIBUTION = (
    "Centraal Bureau voor de Statistiek (CBS). CBS Postcode4 statistieken 2024 via PDOK. CC BY 4.0."
)
TITLE = "CBS Postcode4 statistieken 2024 (PDOK)"
JAAR = 2024
_MAX_PAGES = 80


class PdokPostcode4Fetcher:
    source_id = SOURCE_ID

    def fetch(self, ctx: FetchContext) -> FetchResult:
        if ctx.demo:
            text = package_path("fixtures", "pdok_pc4_responses.json").read_text(encoding="utf-8")
            payload = load_json_text(text)
            if not isinstance(payload, list):
                raise FetchError("PDOK fixture is not a JSON array of responses.")
            centroids = _centroids_from_pages(payload)
            print(f"Demo geometry: {len(centroids)} postcode4 centroids from recorded responses.")
            return FetchResult(
                source_id=self.source_id,
                centroids=centroids,
                centroid_retrieved_at=None,
            )

        cache_path = ctx.root / "data" / "reference" / "pc4_centroids.json"
        cached, absent, cached_at = _read_cache(cache_path)
        missing = set(ctx.needed_postcodes) - set(cached) - absent
        if cached and not missing:
            print(f"Using cached PDOK centroids ({len(cached)} postcode4 values).")
            return FetchResult(
                source_id=self.source_id,
                centroids=cached,
                centroid_retrieved_at=cached_at,
            )
        if not cached or len(missing) > 40:
            print("Downloading CBS postcode4 polygons from PDOK to compute centroids.")
            cached = _scan_pages(ITEMS_URL)
            absent = {code for code in ctx.needed_postcodes if code not in cached}
        else:
            numeric = sorted(code for code in missing if code.isdigit())
            print(f"Fetching {len(numeric)} postcode4 geometries missing from the cache.")
            for postcode in numeric:
                url = f"{COLLECTION_URL}?postcode={int(postcode)}&jaarcode={JAAR}&limit=5&f=json"
                page = load_json_bytes(read_url(url))
                found = _centroids_from_pages([page])
                if postcode in found:
                    cached[postcode] = found[postcode]
                else:
                    absent.add(postcode)
                time.sleep(0.1)
        retrieved_at = _write_cache(cache_path, cached, absent)
        print(f"PDOK centroids: {len(cached)}. Absent in CBS 2024: {len(absent)}.")
        return FetchResult(
            source_id=self.source_id,
            centroids=cached,
            centroid_retrieved_at=retrieved_at,
        )


def _scan_pages(start_url: str) -> dict[str, tuple[float, float]]:
    centroids: dict[str, tuple[float, float]] = {}
    url: str | None = start_url
    seen: set[str] = set()
    for page_number in range(1, _MAX_PAGES + 1):
        if url is None or url in seen:
            break
        seen.add(url)
        print(f"  PDOK page {page_number}")
        payload = load_json_bytes(read_url(url))
        centroids.update(_centroids_from_pages([payload]))
        url = _next_link(payload)
        if url is not None:
            time.sleep(0.1)
    if not centroids:
        raise FetchError("PDOK returned no postcode4 centroids.")
    return centroids


def _centroids_from_pages(pages: list[object]) -> dict[str, tuple[float, float]]:
    found: dict[str, tuple[float, float]] = {}
    for page in pages:
        if not isinstance(page, dict):
            continue
        features = page.get("features")
        if not isinstance(features, list):
            continue
        for feature in features:
            parsed = _feature_centroid(feature)
            if parsed is not None:
                postcode, point = parsed
                found.setdefault(postcode, point)
    return found


def _feature_centroid(feature: object) -> tuple[str, tuple[float, float]] | None:
    if not isinstance(feature, dict):
        return None
    properties = feature.get("properties")
    if not isinstance(properties, dict):
        return None
    if properties.get("jaarcode") != JAAR:
        return None
    postcode = properties.get("postcode")
    if isinstance(postcode, bool):
        return None
    if isinstance(postcode, int):
        key = f"{postcode:04d}"
    elif isinstance(postcode, str) and postcode.isdigit():
        key = f"{int(postcode):04d}"
    else:
        return None
    point = centroid_lon_lat(feature.get("geometry"))
    if point is None:
        return None
    return key, point


def _next_link(page: object) -> str | None:
    if not isinstance(page, dict):
        return None
    links = page.get("links")
    if not isinstance(links, list):
        return None
    for link in links:
        if not isinstance(link, dict):
            continue
        if link.get("rel") == "next" and isinstance(link.get("href"), str):
            return str(link["href"])
    return None


def _read_cache(path: Path) -> tuple[dict[str, tuple[float, float]], set[str], str | None]:
    if not path.is_file():
        return {}, set(), None
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise DataError(
            f"Centroid cache {path.name} is not valid UTF-8. Delete it and run fetch again."
        ) from exc
    try:
        payload = load_json_text(text, source=path.name)
    except DataError as exc:
        raise DataError(
            f"Centroid cache {path.name} is not valid JSON. Delete it and run fetch again."
        ) from exc
    if not isinstance(payload, dict):
        return {}, set(), None
    raw = payload.get("centroids")
    retrieved = payload.get("retrieved_at")
    raw_absent = payload.get("absent")
    absent: set[str] = set()
    if isinstance(raw_absent, list):
        absent = {item for item in raw_absent if isinstance(item, str)}
    if not isinstance(raw, dict):
        return {}, absent, None
    centroids: dict[str, tuple[float, float]] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or not isinstance(value, list) or len(value) != 2:
            continue
        lon, lat = value[0], value[1]
        if isinstance(lon, bool) or isinstance(lat, bool):
            continue
        if isinstance(lon, (int, float)) and isinstance(lat, (int, float)):
            centroids[key] = (float(lon), float(lat))
    stamp = retrieved if isinstance(retrieved, str) else None
    return centroids, absent, stamp


def _write_cache(path: Path, centroids: dict[str, tuple[float, float]], absent: set[str]) -> str:
    retrieved_at = datetime.now(UTC).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {
        "source_id": SOURCE_ID,
        "title": TITLE,
        "source_url": COLLECTION_URL,
        "license": LICENSE,
        "license_url": LICENSE_URL,
        "attribution": ATTRIBUTION,
        "jaarcode": JAAR,
        "retrieved_at": retrieved_at,
        "method": (
            "Centroid of the largest exterior ring (WGS84), rounded to 5 decimal places. "
            "Holes are ignored. This is a map anchor for the postcode4 area, not a substation."
        ),
        "centroids": {key: [lon, lat] for key, (lon, lat) in sorted(centroids.items())},
        "absent": sorted(absent),
    }
    encoded = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
    path.write_text(encoded + "\n", encoding="utf-8")
    return retrieved_at
