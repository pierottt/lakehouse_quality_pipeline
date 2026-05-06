from __future__ import annotations

import tempfile
from datetime import datetime
from pathlib import Path

import duckdb
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

from pipeline.config import PipelineConfig
from pipeline.storage import download_raw_file


TAXI_ZONE_LOOKUP_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"

RAW_TRIPS_TABLE_SQL = """
CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.yellow_taxi_trips (
    trip_id TEXT PRIMARY KEY,
    vendor_id INTEGER,
    pickup_datetime TIMESTAMP NOT NULL,
    dropoff_datetime TIMESTAMP NOT NULL,
    passenger_count DOUBLE PRECISION,
    trip_distance DOUBLE PRECISION,
    rate_code_id INTEGER,
    store_and_fwd_flag TEXT,
    pickup_location_id INTEGER,
    dropoff_location_id INTEGER,
    payment_type INTEGER,
    fare_amount DOUBLE PRECISION,
    extra DOUBLE PRECISION,
    mta_tax DOUBLE PRECISION,
    tip_amount DOUBLE PRECISION,
    tolls_amount DOUBLE PRECISION,
    improvement_surcharge DOUBLE PRECISION,
    total_amount DOUBLE PRECISION,
    congestion_surcharge DOUBLE PRECISION,
    airport_fee DOUBLE PRECISION,
    source_year INTEGER NOT NULL,
    source_month INTEGER NOT NULL,
    source_file TEXT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
)
"""

TAXI_ZONES_TABLE_SQL = """
CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.taxi_zone_lookup (
    location_id INTEGER PRIMARY KEY,
    borough TEXT NOT NULL,
    zone TEXT NOT NULL,
    service_zone TEXT
)
"""


def _postgres_connection(config: PipelineConfig):
    return psycopg2.connect(config.postgres_dsn)


def _column_expr(columns: set[str], aliases: tuple[str, ...], cast_type: str) -> str:
    for alias in aliases:
        if alias in columns:
            return f'TRY_CAST("{alias}" AS {cast_type})'
    return f"CAST(NULL AS {cast_type})"


def _build_select_sql(path: Path, config: PipelineConfig) -> str:
    con = duckdb.connect()
    try:
        parquet_columns = {
            row[0]
            for row in con.execute(
                "SELECT name FROM parquet_schema(?) WHERE name IS NOT NULL",
                [str(path)],
            ).fetchall()
        }
    finally:
        con.close()

    mappings = {
        "vendor_id": (("VendorID", "vendor_id"), "INTEGER"),
        "pickup_datetime": (
            ("tpep_pickup_datetime", "lpep_pickup_datetime", "pickup_datetime"),
            "TIMESTAMP",
        ),
        "dropoff_datetime": (
            ("tpep_dropoff_datetime", "lpep_dropoff_datetime", "dropoff_datetime"),
            "TIMESTAMP",
        ),
        "passenger_count": (("passenger_count",), "DOUBLE"),
        "trip_distance": (("trip_distance",), "DOUBLE"),
        "rate_code_id": (("RatecodeID", "rate_code_id"), "INTEGER"),
        "store_and_fwd_flag": (("store_and_fwd_flag",), "VARCHAR"),
        "pickup_location_id": (("PULocationID", "pickup_location_id"), "INTEGER"),
        "dropoff_location_id": (("DOLocationID", "dropoff_location_id"), "INTEGER"),
        "payment_type": (("payment_type",), "INTEGER"),
        "fare_amount": (("fare_amount",), "DOUBLE"),
        "extra": (("extra",), "DOUBLE"),
        "mta_tax": (("mta_tax",), "DOUBLE"),
        "tip_amount": (("tip_amount",), "DOUBLE"),
        "tolls_amount": (("tolls_amount",), "DOUBLE"),
        "improvement_surcharge": (("improvement_surcharge",), "DOUBLE"),
        "total_amount": (("total_amount",), "DOUBLE"),
        "congestion_surcharge": (("congestion_surcharge",), "DOUBLE"),
        "airport_fee": (("Airport_fee", "airport_fee"), "DOUBLE"),
    }
    select_items = [
        f"md5('{config.source_file}' || ':' || CAST(row_number() over () AS VARCHAR)) AS trip_id",
    ]
    for output_column, (aliases, cast_type) in mappings.items():
        select_items.append(f"{_column_expr(parquet_columns, aliases, cast_type)} AS {output_column}")
    select_items.extend(
        [
            f"{config.year} AS source_year",
            f"{config.month} AS source_month",
            f"'{config.source_file}' AS source_file",
        ]
    )

    return f"""
        SELECT {', '.join(select_items)}
        FROM read_parquet('{str(path).replace("'", "''")}')
        WHERE {_column_expr(parquet_columns, mappings["pickup_datetime"][0], "TIMESTAMP")} IS NOT NULL
          AND {_column_expr(parquet_columns, mappings["dropoff_datetime"][0], "TIMESTAMP")} IS NOT NULL
    """


def _python_value(value):
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    if isinstance(value, datetime):
        return value
    if hasattr(value, "item"):
        return value.item()
    return value


def _records_from_dataframe(df: pd.DataFrame) -> list[tuple]:
    clean = df.where(pd.notnull(df), None)
    return [
        tuple(_python_value(value) for value in row)
        for row in clean.itertuples(index=False, name=None)
    ]


def load_staging_period(config: PipelineConfig) -> int:
    with tempfile.TemporaryDirectory() as temp_dir:
        local_file = download_raw_file(config, temp_dir)
        select_sql = _build_select_sql(local_file, config)

        duck = duckdb.connect()
        try:
            row_count = 0
            with _postgres_connection(config) as conn:
                with conn.cursor() as cur:
                    cur.execute(RAW_TRIPS_TABLE_SQL)
                    cur.execute(TAXI_ZONES_TABLE_SQL)
                    _load_taxi_zones(cur)
                    cur.execute(
                        """
                        DELETE FROM raw.yellow_taxi_trips
                        WHERE source_year = %s AND source_month = %s
                        """,
                        (config.year, config.month),
                    )
                    duck.execute(select_sql)
                    while True:
                        frame = duck.fetch_df_chunk(vectors_per_chunk=25)
                        if frame.empty:
                            break
                        _insert_frame(cur, list(frame.columns), frame)
                        row_count += len(frame)
        finally:
            duck.close()
    return row_count


def _load_taxi_zones(cur) -> None:
    zones = pd.read_csv(TAXI_ZONE_LOOKUP_URL)
    zones = zones.rename(
        columns={
            "LocationID": "location_id",
            "Borough": "borough",
            "Zone": "zone",
            "service_zone": "service_zone",
        }
    )[["location_id", "borough", "zone", "service_zone"]]
    zones[["borough", "zone", "service_zone"]] = zones[
        ["borough", "zone", "service_zone"]
    ].fillna("Unknown")

    execute_values(
        cur,
        """
        INSERT INTO raw.taxi_zone_lookup (location_id, borough, zone, service_zone)
        VALUES %s
        ON CONFLICT (location_id) DO UPDATE SET
            borough = EXCLUDED.borough,
            zone = EXCLUDED.zone,
            service_zone = EXCLUDED.service_zone
        """,
        _records_from_dataframe(zones),
        page_size=500,
    )


def _insert_frame(cur, columns: list[str], frame: pd.DataFrame) -> None:
    execute_values(
        cur,
        f"""
        INSERT INTO raw.yellow_taxi_trips ({', '.join(columns)})
        VALUES %s
        ON CONFLICT (trip_id) DO NOTHING
        """,
        _records_from_dataframe(frame),
        page_size=5000,
    )
