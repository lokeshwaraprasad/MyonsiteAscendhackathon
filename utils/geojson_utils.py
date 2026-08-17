import json
from typing import Any

from shapely.geometry import Point, shape
from shapely.geometry.base import BaseGeometry


def parse_geojson_geometry(geojson_text: str) -> BaseGeometry:
    data = json.loads(geojson_text) if isinstance(geojson_text, str) else geojson_text
    if data.get("type") == "Feature":
        return shape(data["geometry"])
    if data.get("type") == "FeatureCollection":
        geoms = [shape(f["geometry"]) for f in data.get("features", [])]
        from shapely.ops import unary_union

        return unary_union(geoms)
    return shape(data)


def point_in_geometry(lat: float, lon: float, geometry: BaseGeometry) -> bool:
    point = Point(lon, lat)
    return geometry.contains(point) or geometry.touches(point)


def geometry_area(geometry: BaseGeometry) -> float:
    return abs(geometry.area)


def boundary_to_geojson_feature(boundary_id: str, name: str, geometry_text: str) -> dict[str, Any]:
    geom = json.loads(geometry_text)
    return {
        "type": "Feature",
        "properties": {"boundary_id": boundary_id, "name": name},
        "geometry": geom,
    }
