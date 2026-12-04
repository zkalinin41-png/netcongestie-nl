from __future__ import annotations

from netcongestie.geometry import centroid_lon_lat
from netcongestie.resources import load_json_text, package_path


def test_square_centroid() -> None:
    geometry = {
        "type": "Polygon",
        "coordinates": [[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0], [0.0, 0.0]]],
    }
    assert centroid_lon_lat(geometry) == (0.5, 0.5)


def test_recorded_pdok_feature_is_in_the_netherlands() -> None:
    fixture = package_path("fixtures", "pdok_pc4_responses.json")
    payload = load_json_text(fixture.read_text(encoding="utf-8"))
    assert isinstance(payload, list)
    assert payload
    first = payload[0]
    assert isinstance(first, dict)
    features = first.get("features")
    assert isinstance(features, list) and features
    feature = features[0]
    assert isinstance(feature, dict)
    point = centroid_lon_lat(feature.get("geometry"))
    assert point is not None
    lon, lat = point
    assert 3.2 < lon < 7.4
    assert 50.5 < lat < 53.7
