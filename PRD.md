# PRD: Open-Source Data Quality Lakehouse Pipeline

## Summary

Build a new local-only portfolio project that demonstrates a production-style data engineering workflow using open-source tools. The platform ingests public NYC Taxi trip data, stores raw and curated data in a MinIO-backed data lake, transforms it into analytics-ready tables with dbt, validates quality with Great Expectations, and exposes monitoring/dashboard views through Metabase.

Primary goal: a reproducible portfolio demo that shows end-to-end data engineering practices, not just basic ETL.

## Product Goals

- Provide a fully local data platform runnable with Docker Compose.
- Demonstrate a lakehouse-style flow: public data source -> Airflow -> MinIO -> DuckDB/PostgreSQL -> dbt -> Great Expectations -> Metabase.
- Show clear separation between raw, staged, and analytics data.
- Surface data quality results as first-class pipeline outputs.
- Include dashboards that communicate pipeline health and business analytics.
- Require no paid cloud services or external credentials.

## Target Users

- Data engineering learners building a serious portfolio project.
- Recruiters or technical reviewers evaluating practical DE skills.
- Developers who want a local reference architecture for ingestion, transformation, data quality, and dashboarding.

## MVP Scope

The MVP ingests NYC Taxi public trip data and processes it through a local lakehouse pipeline.

Core flow:

```text
NYC Taxi public CSV/Parquet
-> Airflow DAG
-> MinIO raw zone
-> DuckDB/PostgreSQL staging
-> dbt transformations
-> Great Expectations checks
-> Metabase dashboards
-> Airflow/pipeline monitoring
```

Included in MVP:

- Docker Compose stack for Airflow, MinIO, PostgreSQL, DuckDB/dbt runner, Great Expectations, and Metabase.
- One scheduled Airflow DAG for ingestion, transformation, validation, and dashboard-ready table refresh.
- Raw data storage in MinIO with partitioned object paths.
- dbt models for staging and marts.
- Great Expectations suites for source and transformed tables.
- Metabase dashboards for taxi analytics and pipeline/data quality monitoring.
- README with setup, architecture diagram, run commands, and screenshots.

Out of scope for MVP:

- Cloud deployment.
- Streaming ingestion.
- Kubernetes.
- User authentication beyond default local service credentials.
- Real-time dashboards.
- Advanced data catalog tooling.

## Functional Requirements

### Data Ingestion

- The system shall download NYC Taxi trip data from a public source.
- The ingestion DAG shall support at least one configurable month of taxi data.
- The raw file shall be stored in MinIO without destructive modification.
- Raw objects shall use a predictable path format such as:

```text
s3://lakehouse/raw/nyc_taxi/year=YYYY/month=MM/<source_file>
```

- The ingestion step shall be idempotent: rerunning the same period should not create duplicate analytics rows.

### Data Lake Storage

- MinIO shall act as the local S3-compatible data lake.
- The lake shall include at minimum:
  - `raw`: source-aligned immutable files.
  - `staging`: cleaned/intermediate files or tables.
  - `mart`: analytics-ready outputs if file-based outputs are used.
- Access credentials shall be local development defaults documented in `.env.example`.

### Transformation

- dbt shall transform raw or staged taxi data into analytics tables.
- Required dbt layers:
  - staging model for normalized taxi trip records.
  - mart model for daily trip summary.
  - mart model for payment type summary.
  - mart model for pickup/dropoff borough or zone summary if lookup data is included.
- dbt models shall include basic tests such as not-null, accepted values, and relationships where applicable.

### Data Quality

- Great Expectations shall validate both source-level and mart-level expectations.
- Required checks:
  - required columns exist.
  - trip timestamps are not null.
  - trip distance is non-negative.
  - fare amount is within a reasonable range.
  - passenger count is within a reasonable range.
  - transformed daily aggregates contain no duplicate date keys.
- Airflow shall fail or clearly mark the validation task failed when critical checks fail.
- Validation results shall be persisted locally so they can be reviewed after a run.

### Dashboarding

- Metabase shall connect to the analytics database.
- Required dashboard cards:
  - total trips by day.
  - total fare revenue by day.
  - average fare and average trip distance.
  - trips by payment type.
  - data quality pass/fail status by pipeline run.
  - latest successful pipeline run timestamp.
- Dashboard setup shall be documented; if fully automated provisioning is too heavy for MVP, seed SQL queries and screenshot instructions are acceptable.

### Monitoring

- Airflow shall provide DAG-level monitoring for task status, retries, duration, and logs.
- A pipeline metadata table shall track:
  - pipeline run ID.
  - source dataset period.
  - ingestion status.
  - dbt status.
  - Great Expectations status.
  - row counts.
  - run start/end timestamps.
- Metabase shall expose basic pipeline health from the metadata table.

## Non-Functional Requirements

- The project must run locally with Docker Compose.
- Setup should complete with a small sample month before scaling to larger data.
- The default run should finish in a reasonable local demo time, target under 10 minutes for one month of data.
- All services must use open-source or free local images/tools.
- The project must be reproducible from a clean clone with documented commands.
- Secrets must not be committed; use `.env.example` for local defaults.
- The architecture should favor clarity over over-engineering.

## Recommended Architecture

- Airflow orchestrates ingestion, dbt runs, Great Expectations validation, and metadata writes.
- MinIO stores raw NYC Taxi data.
- PostgreSQL stores analytics tables, pipeline metadata, Airflow metadata, and serves Metabase.
- DuckDB may be used for efficient local file reads during transformation if simpler than loading all raw data into PostgreSQL first.
- dbt owns analytics table definitions and tests.
- Great Expectations owns explicit data quality suites and validation artifacts.
- Metabase reads from PostgreSQL for dashboards.

Default implementation choice:

```text
Raw files in MinIO
-> Airflow downloads and stores source files
-> DuckDB reads raw files and loads normalized staging tables into PostgreSQL
-> dbt builds marts in PostgreSQL
-> Great Expectations validates PostgreSQL tables
-> Metabase dashboards query PostgreSQL
```

## Success Criteria

- A user can run `docker compose up` and access Airflow, MinIO, PostgreSQL, and Metabase locally.
- A user can trigger one Airflow DAG and produce raw, staged, and mart data.
- dbt models complete successfully and create analytics tables.
- Great Expectations validations run and produce visible results.
- Metabase can display taxi analytics and pipeline health.
- The README explains the architecture, setup, commands, data flow, and expected outputs.
- The project clearly demonstrates production-like data engineering concepts: orchestration, lake storage, transformations, quality checks, observability, and dashboards.

## Test Plan

- Verify Docker Compose starts all services from a clean environment.
- Verify Airflow DAG completes successfully for one NYC Taxi data period.
- Verify MinIO contains the expected raw object path after ingestion.
- Verify PostgreSQL contains staging, mart, and pipeline metadata tables.
- Verify dbt tests pass.
- Verify Great Expectations checks pass on valid data.
- Verify at least one intentionally invalid sample or expectation failure causes the quality task to fail.
- Verify Metabase can query dashboard tables.
- Verify rerunning the same period does not duplicate mart records.

## Milestones

1. Project scaffold: Docker Compose, service configs, `.env.example`, README skeleton.
2. Ingestion: Airflow DAG downloads NYC Taxi data and writes to MinIO.
3. Storage/load: raw data is readable and loaded into PostgreSQL or DuckDB-backed staging.
4. Transformations: dbt staging and mart models are created with tests.
5. Quality: Great Expectations suites validate raw/staged/mart data.
6. Monitoring: pipeline metadata table and Airflow task status are connected.
7. Dashboard: Metabase connects to analytics tables and displays required cards.
8. Polish: documentation, architecture diagram, screenshots, troubleshooting notes.

## Assumptions

- This will be a new local-only project rather than modifying the existing `realtime_log` project.
- NYC Taxi data is the MVP public dataset.
- The project is optimized as a portfolio demo, so reproducibility and clarity are prioritized over distributed-scale performance.
- PostgreSQL will be the main dashboard database; DuckDB may be used as a local processing engine where it simplifies reading files.
- Automated Metabase provisioning is optional for MVP if documented manual dashboard setup is clear and reproducible.
