# Troubleshooting

## Great Expectations cannot connect to PostgreSQL

Check that the Compose stack is running and the database environment variables
match the service credentials.

```bash
make ps
make logs
```

## Validation fails with missing table

Run ingestion and dbt first. The quality runner expects staging, mart, and
metadata tables to already exist.

```bash
make dbt-build
make ge-validate
```

## Validation fails with missing Python driver

The Great Expectations container needs either `psycopg2-binary` or `psycopg`.
Install one in that service image.

## Metabase cannot see new tables

Open the database settings in Metabase and run a manual schema sync. Confirm the
dashboard connection points to the PostgreSQL service name `postgres`, not
`localhost`, when Metabase runs inside Docker.
