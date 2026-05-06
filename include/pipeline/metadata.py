from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import psycopg2
from psycopg2.extras import Json

from pipeline.config import PipelineConfig


METADATA_TABLE_SQL = """
CREATE SCHEMA IF NOT EXISTS metadata;

CREATE TABLE IF NOT EXISTS metadata.pipeline_runs (
    pipeline_run_id TEXT PRIMARY KEY,
    source_dataset_period TEXT NOT NULL,
    raw_uri TEXT,
    ingestion_status TEXT NOT NULL DEFAULT 'pending',
    dbt_status TEXT NOT NULL DEFAULT 'pending',
    great_expectations_status TEXT NOT NULL DEFAULT 'pending',
    raw_row_count BIGINT NOT NULL DEFAULT 0,
    staging_row_count BIGINT NOT NULL DEFAULT 0,
    mart_row_count BIGINT NOT NULL DEFAULT 0,
    run_started_at TIMESTAMPTZ NOT NULL,
    run_ended_at TIMESTAMPTZ,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
)
"""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _connect(config: PipelineConfig):
    return psycopg2.connect(config.postgres_dsn)


def ensure_metadata_table(config: PipelineConfig) -> None:
    with _connect(config) as conn:
        with conn.cursor() as cur:
            cur.execute(METADATA_TABLE_SQL)


def start_run(config: PipelineConfig, run_id: str) -> None:
    ensure_metadata_table(config)
    with _connect(config) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO metadata.pipeline_runs (
                    pipeline_run_id, source_dataset_period,
                    run_started_at, metadata
                )
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (pipeline_run_id) DO UPDATE SET
                    source_dataset_period = EXCLUDED.source_dataset_period,
                    run_started_at = EXCLUDED.run_started_at,
                    run_ended_at = NULL,
                    ingestion_status = 'pending',
                    dbt_status = 'pending',
                    great_expectations_status = 'pending',
                    raw_row_count = 0,
                    staging_row_count = 0,
                    mart_row_count = 0,
                    metadata = EXCLUDED.metadata,
                    updated_at = now()
                """,
                (
                    run_id,
                    f"{config.taxi_type}_taxi_{config.period}",
                    utc_now(),
                    Json({"source_url": config.source_url}),
                ),
            )


def update_run(config: PipelineConfig, run_id: str, **fields: Any) -> None:
    if not fields:
        return
    allowed = {
        "raw_uri",
        "ingestion_status",
        "dbt_status",
        "great_expectations_status",
        "raw_row_count",
        "staging_row_count",
        "mart_row_count",
        "run_ended_at",
        "metadata",
    }
    updates = []
    values: list[Any] = []
    for key, value in fields.items():
        if key not in allowed:
            raise ValueError(f"Unsupported metadata field: {key}")
        updates.append(f"{key} = %s")
        values.append(Json(value) if key == "metadata" else value)
    updates.append("updated_at = now()")
    values.append(run_id)

    with _connect(config) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"UPDATE metadata.pipeline_runs SET {', '.join(updates)} WHERE pipeline_run_id = %s",
                values,
            )


def count_table_rows(config: PipelineConfig, schema: str, table: str) -> int:
    if not schema.replace("_", "").isalnum() or not table.replace("_", "").isalnum():
        raise ValueError("Unsafe schema or table name")

    with _connect(config) as conn:
        with conn.cursor() as cur:
            cur.execute(f'SELECT count(*) FROM "{schema}"."{table}"')
            row = cur.fetchone()
    return int(row[0]) if row else 0
