from typing import Any

import httpx
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.retry import retry_call
from app.ingestion.base import IngestionResult



def fetch_city_objects() -> dict:
    lat, lon, radius = settings.city_latitude, settings.city_longitude, settings.overpass_radius_meters
    query = f"""[out:json][timeout:45];
(
  node(around:{radius},{lat},{lon})[amenity~\"^(hospital|clinic|school|university|library|police|fire_station|bus_station|marketplace)$\"];
  way(around:{radius},{lat},{lon})[amenity~\"^(hospital|clinic|school|university|library|police|fire_station|bus_station|marketplace)$\"];
  relation(around:{radius},{lat},{lon})[amenity~\"^(hospital|clinic|school|university|library|police|fire_station|bus_station|marketplace)$\"];
  node(around:{radius},{lat},{lon})[leisure=park];
  way(around:{radius},{lat},{lon})[leisure=park];
  relation(around:{radius},{lat},{lon})[leisure=park];
  node(around:{radius},{lat},{lon})[public_transport=station];
  way(around:{radius},{lat},{lon})[public_transport=station];
  node(around:{radius},{lat},{lon})[public_transport=platform];
  node(around:{radius},{lat},{lon})[highway=bus_stop];
);
out center tags;"""
    def request() -> dict:
        with httpx.Client(timeout=60, headers={"User-Agent": "UrbanDataPlatform/0.1 (educational portfolio project)"}) as client:
            response = client.post(settings.overpass_url, data={"data": query})
            response.raise_for_status()
            return response.json()

    return retry_call(request, attempts=3, initial_delay=3, retry_on=_is_retryable_http_error)


def _is_retryable_http_error(error: Exception) -> bool:
    if isinstance(error, httpx.HTTPStatusError):
        return error.response.status_code == 429 or error.response.status_code >= 500
    return isinstance(error, httpx.TransportError)


def transform_objects(payload: dict) -> list[dict[str, Any]]:
    rows = []
    for element in payload.get("elements", []):
        tags = element.get("tags", {})
        if "lat" in element and "lon" in element:
            lat, lon = element["lat"], element["lon"]
        elif "center" in element:
            lat, lon = element["center"]["lat"], element["center"]["lon"]
        else:
            continue
        category = (tags.get("amenity") or tags.get("leisure") or tags.get("public_transport")
                    or ("bus_stop" if tags.get("highway") == "bus_stop" else "other"))
        rows.append({
            "osm_type": element["type"], "osm_id": element["id"],
            "name": tags.get("name") or tags.get("name:ru"), "category": category,
            "latitude": float(lat), "longitude": float(lon), "tags": tags,
            "source": "openstreetmap",
        })
    return rows


def load_city_objects(db: Session) -> IngestionResult:
    from app.models.city_object import CityObject

    payload = fetch_city_objects()
    rows = transform_objects(payload)
    if rows:
        statement = insert(CityObject).values(rows)
        statement = statement.on_conflict_do_update(
            constraint="uq_city_object_osm",
            set_={key: getattr(statement.excluded, key) for key in [
                "name", "category", "latitude", "longitude", "tags", "source",
            ]},
        )
        db.execute(statement)
    return IngestionResult("openstreetmap", len(rows), len(rows), {
        "generator": payload.get("generator"),
        "radius_meters": settings.overpass_radius_meters,
    })
