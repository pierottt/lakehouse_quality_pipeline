from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = ROOT / "include"
if str(INCLUDE) not in sys.path:
    sys.path.insert(0, str(INCLUDE))

from pipeline.commands import run_shell_command
from pipeline.config import PipelineConfig
from pipeline.loader import load_staging_period
from pipeline.metadata import count_table_rows, start_run, update_run, utc_now
from pipeline.storage import ingest_raw_file


def main() -> int:
    config = PipelineConfig()
    run_id = f"local__{config.period}"
    start_run(config, run_id)

    try:
        raw = ingest_raw_file(config)
        update_run(
            config,
            run_id,
            raw_uri=raw["raw_uri"],
            ingestion_status="success",
            metadata=raw,
        )
        rows = load_staging_period(config)
        update_run(config, run_id, raw_row_count=rows, staging_row_count=rows)
        run_shell_command(config.dbt_command)
        mart_rows = count_table_rows(config, "mart", "mart_daily_trip_summary")
        update_run(config, run_id, dbt_status="success", mart_row_count=mart_rows)
        run_shell_command(config.ge_command, {"PIPELINE_RUN_ID": run_id})
        update_run(
            config,
            run_id,
            great_expectations_status="success",
            run_ended_at=utc_now(),
        )
        print(f"Pipeline completed for {config.period}: {rows} staging rows")
        return 0
    except Exception:
        update_run(config, run_id, run_ended_at=utc_now())
        raise


if __name__ == "__main__":
    raise SystemExit(main())
