"""Начальная схема хранилища.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-04
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "weather_observations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("city", sa.String(length=120), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("temperature_c", sa.Float(), nullable=True),
        sa.Column("feels_like_c", sa.Float(), nullable=True),
        sa.Column("precipitation_mm", sa.Float(), nullable=True),
        sa.Column("wind_speed_kmh", sa.Float(), nullable=True),
        sa.Column("relative_humidity_pct", sa.Integer(), nullable=True),
        sa.Column("weather_code", sa.Integer(), nullable=True),
        sa.Column("source", sa.String(length=80), nullable=False, server_default="open-meteo"),
        sa.Column("raw_payload", sa.JSON(), nullable=False),
        sa.UniqueConstraint("city", "observed_at", name="uq_weather_city_time"),
    )
    op.create_index("ix_weather_observations_city", "weather_observations", ["city"])
    op.create_index("ix_weather_observations_observed_at", "weather_observations", ["observed_at"])

    op.create_table(
        "city_objects",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("osm_type", sa.String(length=12), nullable=False),
        sa.Column("osm_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=300), nullable=True),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(length=80), nullable=False, server_default="openstreetmap"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("osm_type", "osm_id", name="uq_city_object_osm"),
    )
    op.create_index("ix_city_objects_name", "city_objects", ["name"])
    op.create_index("ix_city_objects_category", "city_objects", ["category"])

    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("records_received", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("records_upserted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=False),
    )
    op.create_index("ix_ingestion_runs_source", "ingestion_runs", ["source"])
    op.create_index("ix_ingestion_runs_status", "ingestion_runs", ["status"])
    op.create_index(
        "uq_ingestion_runs_active_source", "ingestion_runs", ["source"],
        unique=True, postgresql_where=sa.text("status = 'running'"),
    )


def downgrade() -> None:
    op.drop_index("uq_ingestion_runs_active_source", table_name="ingestion_runs")
    op.drop_index("ix_ingestion_runs_status", table_name="ingestion_runs")
    op.drop_index("ix_ingestion_runs_source", table_name="ingestion_runs")
    op.drop_table("ingestion_runs")
    op.drop_index("ix_city_objects_category", table_name="city_objects")
    op.drop_index("ix_city_objects_name", table_name="city_objects")
    op.drop_table("city_objects")
    op.drop_index("ix_weather_observations_observed_at", table_name="weather_observations")
    op.drop_index("ix_weather_observations_city", table_name="weather_observations")
    op.drop_table("weather_observations")
