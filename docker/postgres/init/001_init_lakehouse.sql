\set airflow_db `echo "$AIRFLOW_DB"`
\set metabase_db `echo "$METABASE_DB"`

SELECT 'CREATE DATABASE ' || quote_ident(:'airflow_db')
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = :'airflow_db')\gexec

SELECT 'CREATE DATABASE ' || quote_ident(:'metabase_db')
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = :'metabase_db')\gexec

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS mart;
CREATE SCHEMA IF NOT EXISTS quality;
CREATE SCHEMA IF NOT EXISTS metadata;

CREATE TABLE IF NOT EXISTS metadata.pipeline_runs (
    pipeline_run_id text PRIMARY KEY,
    source_dataset_period text NOT NULL,
    raw_uri text,
    ingestion_status text NOT NULL DEFAULT 'pending',
    dbt_status text NOT NULL DEFAULT 'pending',
    great_expectations_status text NOT NULL DEFAULT 'pending',
    raw_row_count bigint NOT NULL DEFAULT 0,
    staging_row_count bigint NOT NULL DEFAULT 0,
    mart_row_count bigint NOT NULL DEFAULT 0,
    run_started_at timestamptz NOT NULL DEFAULT now(),
    run_ended_at timestamptz,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
