from datetime import datetime

from pydantic import BaseModel, ConfigDict


class WeatherItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    observed_at: datetime
    temperature_c: float | None
    feels_like_c: float | None
    precipitation_mm: float | None
    wind_speed_kmh: float | None
    relative_humidity_pct: int | None
    weather_code: int | None


class CityObjectItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str | None
    category: str
    latitude: float
    longitude: float


class IngestionRunItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    source: str
    status: str
    records_received: int
    records_upserted: int
    started_at: datetime
    finished_at: datetime | None
    error_message: str | None
