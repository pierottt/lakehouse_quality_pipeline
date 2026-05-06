# Great Expectations Validation

This directory owns the explicit data quality contract for the lakehouse demo.

## Files

- `expectation_suites/nyc_taxi_quality.json` defines table-level checks.
- `validate.py` executes the checks against PostgreSQL and writes run artifacts.
- `validation_results/` is created at runtime and should contain JSON plus Markdown summaries.

## Runtime contract

The validator expects PostgreSQL analytics tables produced by ingestion and dbt. Defaults are:

| Variable | Default |
| --- | --- |
| `POSTGRES_HOST` | `postgres` |
| `POSTGRES_PORT` | `5432` |
| `POSTGRES_DB` | `lakehouse` |
| `POSTGRES_USER` | `lakehouse` |
| `POSTGRES_PASSWORD` | `lakehouse` |
| `RAW_SCHEMA` | `raw` |
| `RAW_TAXI_TABLE` | `yellow_taxi_trips` |
| `STAGING_SCHEMA` | `staging` |
| `STAGING_TAXI_TABLE` | `stg_nyc_taxi_trips` |
| `MART_SCHEMA` | `mart` |
| `MART_DAILY_TABLE` | `mart_daily_trip_summary` |
| `METADATA_SCHEMA` | `metadata` |
| `PIPELINE_RUNS_TABLE` | `pipeline_runs` |

Run through Compose:

```bash
make ge-validate
```

Run locally, when a PostgreSQL client driver is installed:

```bash
python great_expectations/validate.py
```

Raw source checks are retained as non-blocking profiling checks because the raw
zone is immutable. Critical staging and mart failures return exit code `1`,
allowing Airflow to mark the validation task failed.
