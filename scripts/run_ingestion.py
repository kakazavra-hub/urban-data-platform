import argparse
import json

from app.db.session import SessionLocal
from app.services.ingestion_service import run_all, run_source


def main() -> None:
    parser = argparse.ArgumentParser(description="Загрузка данных Urban Data Platform")
    parser.add_argument("--source", choices=["all", "open-meteo", "openstreetmap"], default="all")
    args = parser.parse_args()

    with SessionLocal() as db:
        result = run_all(db) if args.source == "all" else run_source(db, args.source)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
