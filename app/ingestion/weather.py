from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.retry import retry_call
from app.ingestion.base import IngestionResult



def fetch_weather() -> dict:
    params = {
        "latitude": settings.city_latitude,
        "longitude": settings.city_longitude,
        "hourly": ",".join([
            "temperature_2m", "apparent_temperature", "precipitation", "wind_speed_10m",
            "relative_humidity_2m", "weather_code",
        ]),
        "past_days": 7,
        "forecast_days": 1,
        "timezone": settings.city_timezone,
    }
    def request() -> dict:
        with httpx.Client(timeout=30) as client:
            response = client.get(settings.open_meteo_base_url, params=params)
            response.raise_for_status()
            return response.json()

    return retry_call(request, attempts=3, initial_delay=2, retry_on=_is_retryable_http_error)


def _is_retryable_http_error(error: Exception) -> bool:
    if isinstance(error, httpx.HTTPStatusError):
        return error.response.status_code == 429 or error.response.status_code >= 500
    return isinstance(error, httpx.TransportError)


def transform_weather(payload: dict) -> list[dict]:
    hourly = payload.get("hourly", {})
    times = hourly.get("time", [])
    if not times:
        raise ValueError("Источник погоды вернул пустой почасовой ряд.")
    result = []
    tz = ZoneInfo(settings.city_timezone)
    for index, timestamp in enumerate(times):
        observed_at = datetime.fromisoformat(timestamp).replace(tzinfo=tz)
        result.append({
            "city": settings.city_name,
            "observed_at": observed_at,
            "temperature_c": _at(hourly, "temperature_2m", index),
            "feels_like_c": _at(hourly, "apparent_temperature", index),
            "precipitation_mm": _at(hourly, "precipitation", index),
            "wind_speed_kmh": _at(hourly, "wind_speed_10m", index),
            "relative_humidity_pct": _at(hourly, "relative_humidity_2m", index),
            "weather_code": _at(hourly, "weather_code", index),
            "source": "open-meteo",
            "raw_payload": {
                "time": timestamp,
                "temperature_2m": _at(hourly, "temperature_2m", index),
                "apparent_temperature": _at(hourly, "apparent_temperature", index),
                "precipitation": _at(hourly, "precipitation", index),
                "wind_speed_10m": _at(hourly, "wind_speed_10m", index),
                "relative_humidity_2m": _at(hourly, "relative_humidity_2m", index),
                "weather_code": _at(hourly, "weather_code", index),
            },
        })
    return result


def _at(data: dict, key: str, index: int):
    values = data.get(key, [])
    return values[index] if index < len(values) else None


def load_weather(db: Session) -> IngestionResult:
    from app.models.weather import WeatherObservation

    payload = fetch_weather()
    rows = transform_weather(payload)
    upserted = 0
    if rows:
        statement = insert(WeatherObservation).values(rows)
        statement = statement.on_conflict_do_update(
            constraint="uq_weather_city_time",
            set_={key: getattr(statement.excluded, key) for key in [
                "temperature_c", "feels_like_c", "precipitation_mm", "wind_speed_kmh",
                "relative_humidity_pct", "weather_code", "raw_payload", "source",
            ]},
        )
        db.execute(statement)
        upserted = len(rows)
    return IngestionResult("open-meteo", len(rows), upserted, {
        "timezone": payload.get("timezone"),
        "latitude": payload.get("latitude"),
        "longitude": payload.get("longitude"),
    })
