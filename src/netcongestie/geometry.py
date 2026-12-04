"""Centroids from GeoJSON polygons. Holes are ignored on purpose."""

from __future__ import annotations


def centroid_lon_lat(geometry: object) -> tuple[float, float] | None:
    """Return the centroid of the largest exterior ring, rounded to 5 decimals.

    Coordinates are WGS84 longitude, latitude, as GeoJSON stores them.
    Five decimals is about one metre. The point is a map anchor for the
    postcode area, not a substation location.
    """

    best: tuple[float, float, float] | None = None
    for ring in _exteriors(geometry):
        lon, lat, area = _ring_centroid(ring)
        if best is None or abs(area) > abs(best[2]):
            best = (lon, lat, area)
    if best is None:
        return None
    return (round(best[0], 5), round(best[1], 5))


def _exteriors(geometry: object) -> list[list[tuple[float, float]]]:
    if not isinstance(geometry, dict):
        return []
    kind = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if not isinstance(kind, str) or not isinstance(coordinates, list):
        return []
    rings: list[list[tuple[float, float]]] = []
    if kind == "Polygon":
        ring = _ring(coordinates[0] if coordinates else None)
        if ring is not None:
            rings.append(ring)
    elif kind == "MultiPolygon":
        for polygon in coordinates:
            if isinstance(polygon, list) and polygon:
                ring = _ring(polygon[0])
                if ring is not None:
                    rings.append(ring)
    return rings


def _ring(value: object) -> list[tuple[float, float]] | None:
    if not isinstance(value, list) or len(value) < 3:
        return None
    ring: list[tuple[float, float]] = []
    for point in value:
        if not isinstance(point, list) or len(point) < 2:
            return None
        x, y = point[0], point[1]
        if isinstance(x, bool) or isinstance(y, bool):
            return None
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            return None
        ring.append((float(x), float(y)))
    if ring[0] != ring[-1]:
        ring.append(ring[0])
    return ring


def _ring_centroid(ring: list[tuple[float, float]]) -> tuple[float, float, float]:
    cross_sum = 0.0
    cx = 0.0
    cy = 0.0
    for index in range(len(ring) - 1):
        x1, y1 = ring[index]
        x2, y2 = ring[index + 1]
        cross = x1 * y2 - x2 * y1
        cross_sum += cross
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross
    area = cross_sum / 2.0
    if area == 0.0:
        count = max(len(ring) - 1, 1)
        lon = sum(point[0] for point in ring[:-1]) / count
        lat = sum(point[1] for point in ring[:-1]) / count
        return lon, lat, 0.0
    return cx / (6.0 * area), cy / (6.0 * area), area
