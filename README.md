# Open-Source Data Quality Lakehouse Pipeline

Local portfolio project for ingesting NYC Taxi data into a lakehouse-style flow,
transforming it with dbt, validating it with Great Expectations, and monitoring
the results in Metabase.

## Architecture

```text
NYC Taxi public CSV/Parquet
-> Airflow DAG
-> MinIO raw zone
-> PostgreSQL raw tables
-> dbt staging views and mart tables
-> Great Expectations quality gate
-> Metabase dashboards
```

PostgreSQL is the analytics and metadata store. MinIO stores immutable raw
objects. Airflow orchestrates ingestion, transformation, validation, and
metadata updates.

## Setup

Prerequisites:

- Docker Desktop or Docker Engine with Compose.
- Make, or run the equivalent `docker compose` commands manually.

Start the stack:

```bash
make up
```

Expected local services:

| Service | URL |
| --- | --- |
| Airflow | `http://localhost:8080` |
| MinIO Console | `http://localhost:9001` |
| Metabase | `http://localhost:3000` |
| PostgreSQL | `localhost:5432` |

Trigger the Airflow DAG for one NYC Taxi source period. The expected flow is:

1. raw source file lands in MinIO under `raw/nyc_taxi/year=YYYY/month=MM/`;
2. normalized raw trip records are loaded into PostgreSQL;
3. dbt creates staging views and mart tables;
4. Great Expectations writes validation artifacts;
5. Metabase queries the mart and metadata schemas.

## Commands

```bash
make ps
make logs
make dbt-build
make dbt-test
make ge-validate
make down
```

`make ge-validate` runs the quality gate in `great_expectations/validate.py`.
Critical failures return exit code `1`.

## Data Quality Checks

The validator checks:

- required staging and mart columns exist;
- required raw source columns exist;
- pickup and dropoff timestamps are not null;
- `trip_distance` is non-negative and below the configured upper bound;
- `fare_amount` is within a reasonable range;
- `passenger_count` is within a reasonable range;
- daily aggregate rows have no duplicate `pickup_date` keys.

Validation results are written to:

```text
great_expectations/validation_results/
```

Each run produces a JSON payload and a Markdown summary.

## Dashboard

Use `dashboards/metabase_cards.sql` to create the required Metabase cards:

- total trips by day;
- total fare revenue by day;
- average fare and average trip distance;
- trips by payment type;
- data quality pass/fail status by pipeline run;
- latest successful pipeline run timestamp.

Detailed setup guidance is in `dashboards/README.md`.

## Expected Outputs

After a successful run:

- MinIO contains the monthly raw NYC Taxi object.
- PostgreSQL contains raw, staging, mart, and metadata tables.
- dbt build and tests pass.
- Great Expectations validation exits successfully and writes artifacts.
- Metabase displays analytics and pipeline health cards.

## Troubleshooting

If validation cannot connect to PostgreSQL, confirm the stack is running:

```bash
make ps
make logs
```

If validation reports missing tables, run ingestion and dbt before the quality
gate. If Metabase cannot see tables, run a manual schema sync from Metabase
database settings.

Additional notes are in `docs/troubleshooting.md`.
