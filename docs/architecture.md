# Architecture

```text
NYC Taxi public data
  -> Airflow ingestion DAG
  -> MinIO raw object storage
  -> PostgreSQL raw tables
  -> dbt staging views and marts
  -> Great Expectations validation
  -> Metabase dashboards
```

## Data Zones

- `raw`: source-aligned files in MinIO, partitioned by year and month.
- `staging`: dbt views over normalized raw trip records in PostgreSQL.
- `mart`: dashboard-ready aggregates in PostgreSQL.
- `metadata`: pipeline run status and row counts.

## Quality Gate

The validation step reads raw, staging, mart, and metadata tables from
PostgreSQL. Raw checks profile immutable source outliers, while critical staging
and mart suite failures return a nonzero exit code, so the Airflow task should
fail visibly and preserve JSON/Markdown results under
`great_expectations/validation_results`.
