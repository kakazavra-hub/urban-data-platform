import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ingestion.openstreetmap import load_city_objects
from app.ingestion.weather import load_weather
from app.models.ingestion_run import IngestionRun
from app.services.exceptions import IngestionAlreadyRunning

logger = logging.getLogger(__name__)


def run_source(db: Session, source: str) -> dict:
    now = datetime.now(UTC)
    stale_before = now - timedelta(hours=2)
    db.execute(
        update(IngestionRun)
        .where(
            IngestionRun.source == source,
            IngestionRun.status == "running",
            IngestionRun.started_at < stale_before,
        )
        .values(status="failed", finished_at=now,
                error_message="Запуск автоматически закрыт: превышено допустимое время выполнения.")
    )
    db.commit()

    run = IngestionRun(source=source, status="running")
    db.add(run)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise IngestionAlreadyRunning(f"Загрузка источника {source} уже выполняется.") from exc
    db.refresh(run)
    try:
        result = load_weather(db) if source == "open-meteo" else load_city_objects(db)
        run.status = "success"
        run.records_received = result.records_received
        run.records_upserted = result.records_upserted
        run.metadata_json = result.metadata
        run.finished_at = datetime.now(UTC)
        db.commit()
        return {"run_id": run.id, "source": source, "status": run.status,
                "records_received": run.records_received, "records_upserted": run.records_upserted}
    except Exception as exc:
        db.rollback()
        run = db.get(IngestionRun, run.id)
        if run:
            run.status = "failed"
            run.error_message = str(exc)[:4000]
            run.finished_at = datetime.now(UTC)
            db.commit()
        logger.exception("Ошибка загрузки источника %s", source)
        raise


def run_all(db: Session) -> list[dict]:
    results = []
    errors = []
    for source in ("open-meteo", "openstreetmap"):
        try:
            results.append(run_source(db, source))
        except Exception as exc:  # one source must not prevent the next source
            errors.append({"source": source, "error": str(exc)})
    if errors and not results:
        raise RuntimeError(f"Не удалось загрузить данные: {errors}")
    return results + ([{"status": "partial_failure", "errors": errors}] if errors else [])
