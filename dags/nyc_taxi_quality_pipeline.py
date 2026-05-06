from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from airflow.decorators import dag, task
from airflow.operators.python import get_current_context

INCLUDE_PATH = Path(__file__).resolve().parents[1] / "include"
if str(INCLUDE_PATH) not in sys.path:
    sys.path.insert(0, str(INCLUDE_PATH))

from pipeline.commands import run_shell_command
from pipeline.config import PipelineConfig
from pipeline.loader import load_staging_period
from pipeline.metadata import count_table_rows, start_run, update_run, utc_now
from pipeline.storage import ingest_raw_file


def _config_from_context() -> PipelineConfig:
    context = get_current_context()
    dag_run = context.get("dag_run")
    dag_conf = dag_run.conf if dag_run and dag_run.conf else {}
    return PipelineConfig.from_airflow_context(dag_conf)


def _run_id() -> str:
    context = get_current_context()
    dag_run = context.get("dag_run")
    return dag_run.run_id if dag_run else context["run_id"]


@dag(
    dag_id="nyc_taxi_quality_pipeline",
    start_date=datetime(2024, 1, 1),
    schedule="@monthly",
    catchup=False,
    tags=["lakehouse", "nyc-taxi", "data-quality"],
    default_args={"retries": 1},
)
def nyc_taxi_quality_pipeline():
    @task
    def initialize_run() -> str:
        config = _config_from_context()
        run_id = _run_id()
        start_run(config, run_id)
        return run_id

    @task
    def ingest_raw(pipeline_run_id: str) -> dict:
        config = _config_from_context()
        try:
            result = ingest_raw_file(config)
            update_run(
                config,
                pipeline_run_id,
                raw_uri=result["raw_uri"],
                ingestion_status="success",
                metadata={
                    "source_url": result["source_url"],
                    "source_file": result["source_file"],
                    "size_bytes": result["size_bytes"],
                    "raw_already_existed": result["already_existed"],
                },
            )
            return dict(result)
        except Exception:
            update_run(config, pipeline_run_id, ingestion_status="failed", run_ended_at=utc_now())
            raise

    @task
    def load_staging(pipeline_run_id: str, raw_result: dict) -> int:
        config = _config_from_context()
        row_count = load_staging_period(config)
        update_run(config, pipeline_run_id, raw_row_count=row_count, staging_row_count=row_count)
        return row_count

    @task
    def run_dbt(pipeline_run_id: str, row_count: int) -> str:
        config = _config_from_context()
        try:
            result = run_shell_command(config.dbt_command)
            mart_rows = count_table_rows(config, "mart", "mart_daily_trip_summary")
            update_run(config, pipeline_run_id, dbt_status="success", mart_row_count=mart_rows)
            return result.stdout[-4000:]
        except Exception:
            update_run(config, pipeline_run_id, dbt_status="failed", run_ended_at=utc_now())
            raise

    @task
    def run_great_expectations(pipeline_run_id: str, dbt_output: str) -> str:
        config = _config_from_context()
        try:
            result = run_shell_command(config.ge_command, {"PIPELINE_RUN_ID": pipeline_run_id})
            update_run(
                config,
                pipeline_run_id,
                great_expectations_status="success",
                run_ended_at=utc_now(),
            )
            return result.stdout[-4000:]
        except Exception:
            update_run(
                config,
                pipeline_run_id,
                great_expectations_status="failed",
                run_ended_at=utc_now(),
            )
            raise

    run_id = initialize_run()
    raw_result = ingest_raw(run_id)
    row_count = load_staging(run_id, raw_result)
    dbt_output = run_dbt(run_id, row_count)
    run_great_expectations(run_id, dbt_output)


nyc_taxi_quality_pipeline()
