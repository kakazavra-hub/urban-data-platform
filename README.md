# Urban Data Platform — Челябинск

**Urban Data Platform** — платформа сбора, хранения и анализа открытых городских данных Челябинска. Проект объединяет погодные показатели и объекты городской инфраструктуры в едином хранилище, предоставляет REST API и русскоязычную аналитическую панель.

> Текущий релиз: `0.1.0` — рабочее ядро платформы. Это портфолио-проект, а не официальный сервис администрации Челябинска. Данные могут быть неполными и зависят от внешних поставщиков.

## Возможности

- Загрузка почасовой погоды за последние 7 дней и ближайший прогноз из Open-Meteo.
- Загрузка объектов инфраструктуры в радиусе 10 км от центра Челябинска через Overpass API: школы, медицинские учреждения, библиотеки, парки, транспортные объекты и другие категории.
- Хранение данных в PostgreSQL.
- Повторяемая загрузка с обновлением существующих записей по естественным ключам (upsert).
- Защита от параллельных запусков одного источника и закрытие зависших запусков.
- Версионируемая схема PostgreSQL через Alembic.
- Журналирование запусков загрузки, количества записей и ошибок.
- REST API на FastAPI с документацией OpenAPI.
- Русскоязычная панель Streamlit: погодная динамика, распределение объектов, интерактивная карта и история загрузок.
- dbt-модели для ежедневной сводки погоды и инфраструктуры по категориям.
- DAG для Apache Airflow с ежедневным запуском загрузки.
- Docker Compose для локального запуска.

## Архитектура

```text
                  ┌───────────────────────┐
                  │ Внешние источники     │
                  │ Open-Meteo / Overpass │
                  └───────────┬───────────┘
                              │ HTTP API
                              ▼
                  ┌───────────────────────┐
                  │ Python ingestion      │
                  │ retry / validation    │
                  │ transform / upsert    │
                  └───────────┬───────────┘
                              ▼
                  ┌───────────────────────┐
                  │ PostgreSQL            │
                  │ weather_observations  │
                  │ city_objects          │
                  │ ingestion_runs        │
                  └───────────┬───────────┘
                              │
                 ┌────────────┴────────────┐
                 ▼                         ▼
       ┌──────────────────┐      ┌──────────────────┐
       │ dbt              │      │ FastAPI          │
       │ staging / marts  │      │ REST API         │
       └──────────────────┘      └────────┬─────────┘
                                          ▼
                                ┌────────────────────┐
                                │ Streamlit dashboard│
                                └────────────────────┘

       Apache Airflow — отдельный оркестратор (профиль Compose)
```

Подробности и принятые решения: [`docs/architecture.md`](docs/architecture.md).
План следующих инженерных этапов: [`docs/roadmap.md`](docs/roadmap.md).

## Технологии

| Область | Технологии |
|---|---|
| Язык и загрузка | Python 3.12, HTTPX, встроенные повторные попытки |
| Хранилище | PostgreSQL 16, SQLAlchemy 2 |
| API | FastAPI, Pydantic |
| Аналитика | SQL, dbt Core, dbt-postgres |
| Оркестрация | Apache Airflow (дополнительный профиль) |
| Интерфейс | Streamlit, Plotly, PyDeck |
| Инфраструктура | Docker, Docker Compose |
| Качество | pytest, Ruff |

## Быстрый запуск

### Требования

- Docker и Docker Compose v2.
- Доступ к интернету для получения данных из Open-Meteo и Overpass.
- Свободные порты `5432`, `8000` и `8501`. При включении Airflow дополнительно нужен порт `8080`.

### 1. Подготовить конфигурацию

```bash
cp .env.example .env
```

При необходимости измени пароль PostgreSQL в `.env`. Если меняешь `POSTGRES_USER`, `POSTGRES_PASSWORD` или `POSTGRES_DB`, синхронно обнови `DATABASE_URL`.

### 2. Запустить сервисы

```bash
docker compose up --build -d
```

Будут запущены:

| Сервис | Адрес |
|---|---|
| Веб-панель | http://localhost:8501 |
| REST API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| Проверка API | http://localhost:8000/health |
| PostgreSQL | localhost:5432 |

### 3. Загрузить данные

Открой панель и нажми **«Запустить загрузку»**. Либо выполни запрос:

```bash
curl -X POST "http://localhost:8000/api/v1/ingestion/run?source=all"
```

Можно запустить только один источник:

```bash
curl -X POST "http://localhost:8000/api/v1/ingestion/run?source=open-meteo"
curl -X POST "http://localhost:8000/api/v1/ingestion/run?source=openstreetmap"
```

Первая загрузка объектов Overpass может занять некоторое время. Публичные экземпляры Overpass ограничены по ресурсам; не запускай частые параллельные загрузки.

### 4. Остановить сервисы

```bash
docker compose down
```

Чтобы удалить также локальную базу данных:

```bash
docker compose down -v
```

Команда `down -v` безвозвратно удаляет volume PostgreSQL.

### Запуск загрузки из командной строки

После запуска PostgreSQL и настройки `.env` можно вызвать загрузчик напрямую:

```bash
python scripts/run_ingestion.py --source all
python scripts/run_ingestion.py --source open-meteo
```

## REST API

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/health` | Проверка доступности API |
| `GET` | `/ready` | Проверка доступности базы данных |
| `GET` | `/api/v1/summary` | Сводные показатели платформы |
| `GET` | `/api/v1/weather?days=7` | Погодные наблюдения за период (1–30 дней) |
| `GET` | `/api/v1/objects?limit=2000` | Объекты городской инфраструктуры |
| `GET` | `/api/v1/objects?category=school` | Фильтрация объектов по категории |
| `GET` | `/api/v1/ingestion/runs?limit=20` | История загрузок |
| `POST` | `/api/v1/ingestion/run?source=all` | Запуск загрузки |

Полная интерактивная спецификация доступна в Swagger UI: http://localhost:8000/docs.

## Структура репозитория

```text
urban-data-platform/
├── app/
│   ├── api/              # HTTP-маршруты FastAPI
│   ├── core/             # Конфигурация и логирование
│   ├── dashboard/        # Русскоязычный интерфейс Streamlit
│   ├── db/               # Подключение и применение миграций БД
│   ├── ingestion/        # Клиенты и преобразования источников
│   ├── models/           # ORM-модели
│   ├── schemas/          # Схемы API
│   └── services/         # Сценарии загрузки и журналирование
├── airflow/dags/         # DAG ежедневной загрузки
├── dbt/                  # SQL-модели и тесты dbt
├── docs/                 # Архитектура и инженерные решения
├── migrations/           # Версионируемые миграции Alembic
├── scripts/              # Вспомогательные команды
├── tests/                # Автоматические тесты
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml
```

## Локальная разработка без Docker

Нужен установленный PostgreSQL. Далее:

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -e ".[dev]"
cp .env.example .env
```

В локальном `.env` укажи адрес базы с `localhost`, например:

```env
DATABASE_URL=postgresql+psycopg://urban:urban_local_password@localhost:5432/urban_data
API_BASE_URL=http://localhost:8000
```

Запуск API и панели в отдельных терминалах:

```bash
uvicorn app.main:app --reload
streamlit run app/dashboard/main.py
```

## Тестирование и стиль кода

```bash
pip install -e ".[dev]"
pytest -v
ruff check .
```

Тесты проверяют преобразование ответов внешних API в структуру хранения. Интеграционные тесты с PostgreSQL и контрактные тесты внешних поставщиков — следующий этап развития проекта.

## dbt

dbt-проект находится в каталоге `dbt/`. Для запуска установи адаптер:

```bash
pip install -r requirements-dbt.txt
mkdir -p ~/.dbt
cp dbt/profiles.yml.example ~/.dbt/profiles.yml
```

Затем из каталога `dbt/`:

```bash
dbt debug --profiles-dir ~/.dbt
dbt run --profiles-dir ~/.dbt
dbt test --profiles-dir ~/.dbt
```

В Windows вместо `~/.dbt` используй `%USERPROFILE%\.dbt` и укажи этот каталог в параметре `--profiles-dir`. При необходимости скорректируй `host`, `user`, `password` и `port` в `profiles.yml`.

## Apache Airflow

DAG расположен в `airflow/dags/urban_data_pipeline.py`. Для локального запуска Airflow используй дополнительный профиль Compose:

```bash
docker compose --profile orchestration up -d airflow
```

Веб-интерфейс Airflow: http://localhost:8080. Учетные данные для локального входа смотри в логах контейнера `airflow` после первого запуска. DAG обращается к API приложения по адресу `http://api:8000` и запускает оба загрузчика. В локальной конфигурации используется `SequentialExecutor` и SQLite для метаданных Airflow; это упрощённая конфигурация для демонстрации, не production-развёртывание.

## Источники и ограничения данных

1. **Open-Meteo** — почасовые погодные показатели и прогноз для координат центра Челябинска. Бесплатный публичный API предназначен для некоммерческого использования; при публичном или коммерческом развёртывании проверь актуальные условия и требования к атрибуции: https://open-meteo.com/en/docs и https://open-meteo.com/en/features.
2. **OpenStreetMap через Overpass API** — объекты инфраструктуры в радиусе 10 км от заданного центра. Данные OSM распространяются по ODbL; требуется атрибуция OpenStreetMap и соблюдение условий лицензии: https://www.openstreetmap.org/copyright.
3. **Портал открытых данных РФ** — дополнительное направление для подключения муниципальных и региональных наборов: https://data.gov.ru/datasets. Наличие набора в каталоге ещё не означает, что он содержит актуальные машиночитаемые данные по Челябинску.

Координаты центра города и радиус поиска являются параметрами конфигурации, а не официальной административной границей. Наличие объекта в OpenStreetMap не гарантирует, что он существует или работает в данный момент. Погодные данные модели не являются показаниями локальной метеостанции.

## Безопасность

Текущая версия предназначена для локального запуска и демонстрации. Эндпоинт запуска загрузки не имеет аутентификации. Не публикуй API напрямую в интернет без авторизации, ограничения частоты запросов, защиты секретов и настройки CORS. Не используй пароль из `.env.example` в реальной среде.

## Лицензия

Код проекта распространяется по MIT License (см. `LICENSE`). Это не меняет лицензии исходных данных: для каждого внешнего набора действуют условия его поставщика.
