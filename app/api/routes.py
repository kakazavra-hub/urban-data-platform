from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.city_object import CityObject
from app.models.ingestion_run import IngestionRun
from app.models.weather import WeatherObservation
from app.schemas.dashboard import CityObjectItem, IngestionRunItem, WeatherItem
from app.services.exceptions import IngestionAlreadyRunning
from app.services.ingestion_service import run_all, run_source

router = APIRouter(prefix="/api/v1")


@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):
    weather_count = db.scalar(select(func.count()).select_from(WeatherObservation)) or 0
    object_count = db.scalar(select(func.count()).select_from(CityObject)) or 0
    latest_weather = db.scalar(select(WeatherObservation).order_by(WeatherObservation.observed_at.desc()).limit(1))
    latest_run = db.scalar(select(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(1))
    category_rows = db.execute(select(CityObject.category, func.count()).group_by(CityObject.category)).all()
    return {
        "city": settings.city_name,
        "city_latitude": settings.city_latitude,
        "city_longitude": settings.city_longitude,
        "weather_records": weather_count,
        "city_objects": object_count,
        "latest_temperature_c": latest_weather.temperature_c if latest_weather else None,
        "latest_weather_at": latest_weather.observed_at if latest_weather else None,
        "latest_ingestion_status": latest_run.status if latest_run else "not_started",
        "objects_by_category": [{"category": category, "count": count} for category, count in category_rows],
    }


@router.get("/weather", response_model=list[WeatherItem])
def get_weather(days: int = Query(default=7, ge=1, le=30), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    return db.scalars(select(WeatherObservation).where(WeatherObservation.observed_at >= since)
                      .order_by(WeatherObservation.observed_at)).all()


@router.get("/objects", response_model=list[CityObjectItem])
def get_objects(category: str | None = None, limit: int = Query(default=2000, ge=1, le=10000),
                db: Session = Depends(get_db)):
    statement = select(CityObject).order_by(CityObject.name).limit(limit)
    if category:
        statement = statement.where(CityObject.category == category)
    return db.scalars(statement).all()


@router.get("/ingestion/runs", response_model=list[IngestionRunItem])
def get_runs(limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)):
    return db.scalars(select(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(limit)).all()


@router.post("/ingestion/run")
def start_ingestion(source: str = Query(default="all", pattern="^(all|open-meteo|openstreetmap)$"),
                    db: Session = Depends(get_db)):
    try:
        if source == "all":
            return {"results": run_all(db)}
        return run_source(db, source)
    except IngestionAlreadyRunning as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Ошибка получения данных из источника: {exc}") from exc
