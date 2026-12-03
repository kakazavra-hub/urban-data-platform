from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG(
    dag_id="urban_data_platform_ingestion",
    description="Регулярная загрузка погоды и городской инфраструктуры Челябинска",
    start_date=datetime(2026, 1, 1),
    schedule="0 6 * * *",
    catchup=False,
    default_args={"owner": "urban-data-platform", "retries": 2,
                   "retry_delay": timedelta(minutes=5)},
    tags=["urban-data", "chelyabinsk", "ingestion"],
) as dag:
    BashOperator(
        task_id="ingest_city_data",
        bash_command=(
            "python -c \"import urllib.request; "
            "print(urllib.request.urlopen('http://api:8000/api/v1/ingestion/run?source=all', "
            "timeout=240).read().decode())\""
        ),
    )
