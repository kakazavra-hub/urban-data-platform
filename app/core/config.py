from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Городская аналитическая платформа"
    city_name: str = "Челябинск"
    city_latitude: float = 55.1599
    city_longitude: float = 61.4026
    city_timezone: str = "Asia/Yekaterinburg"
    database_url: str = "postgresql+psycopg://urban:urban_local_password@localhost:5432/urban_data"
    open_meteo_base_url: str = "https://api.open-meteo.com/v1/forecast"
    overpass_url: str = "https://overpass-api.de/api/interpreter"
    overpass_radius_meters: int = 10_000
    api_base_url: str = "http://localhost:8000"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
