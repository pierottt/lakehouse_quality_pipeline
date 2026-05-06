from __future__ import annotations

import os
from dataclasses import dataclass


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


@dataclass(frozen=True)
class PipelineConfig:
    taxi_type: str = _env("NYC_TAXI_TYPE", "yellow")
    year: int = int(_env("NYC_TAXI_YEAR", "2024"))
    month: int = int(_env("NYC_TAXI_MONTH", "01"))
    source_base_url: str = _env(
        "NYC_TAXI_SOURCE_BASE_URL",
        "https://d37ci6vzurychx.cloudfront.net/trip-data",
    )
    s3_endpoint: str = _env("MINIO_ENDPOINT", "minio:9000")
    s3_access_key: str = _env("MINIO_ROOT_USER", _env("AWS_ACCESS_KEY_ID", "minioadmin"))
    s3_secret_key: str = _env(
        "MINIO_ROOT_PASSWORD",
        _env("AWS_SECRET_ACCESS_KEY", "minioadmin"),
    )
    s3_bucket: str = _env("LAKEHOUSE_BUCKET", _env("MINIO_BUCKET", "lakehouse"))
    s3_secure: bool = _env("MINIO_SECURE", "false").lower() == "true"
    postgres_host: str = _env("POSTGRES_HOST", "postgres")
    postgres_port: int = int(_env("POSTGRES_PORT", "5432"))
    postgres_db: str = _env("POSTGRES_DB", "lakehouse")
    postgres_user: str = _env("POSTGRES_USER", "lakehouse")
    postgres_password: str = _env("POSTGRES_PASSWORD", "lakehouse")
    dbt_command: str = _env(
        "DBT_COMMAND",
        "dbt build --project-dir /usr/app/dbt --profiles-dir /usr/app/dbt --target-path /tmp/dbt-target --log-path /tmp/dbt-logs",
    )
    ge_command: str = _env(
        "GE_COMMAND",
        "python /usr/app/great_expectations/validate.py",
    )

    @property
    def period(self) -> str:
        return f"{self.year:04d}-{self.month:02d}"

    @property
    def source_file(self) -> str:
        return f"{self.taxi_type}_tripdata_{self.period}.parquet"

    @property
    def source_url(self) -> str:
        return f"{self.source_base_url.rstrip('/')}/{self.source_file}"

    @property
    def raw_key(self) -> str:
        return (
            "raw/nyc_taxi/"
            f"year={self.year:04d}/month={self.month:02d}/{self.source_file}"
        )

    @property
    def raw_uri(self) -> str:
        return f"s3://{self.s3_bucket}/{self.raw_key}"

    @property
    def postgres_dsn(self) -> str:
        return (
            f"host={self.postgres_host} port={self.postgres_port} "
            f"dbname={self.postgres_db} user={self.postgres_user} "
            f"password={self.postgres_password}"
        )

    @classmethod
    def from_airflow_context(cls, dag_conf: dict | None = None) -> "PipelineConfig":
        cfg = cls()
        dag_conf = dag_conf or {}
        return cls(
            taxi_type=str(dag_conf.get("taxi_type", cfg.taxi_type)),
            year=int(dag_conf.get("year", cfg.year)),
            month=int(dag_conf.get("month", cfg.month)),
            source_base_url=str(dag_conf.get("source_base_url", cfg.source_base_url)),
            s3_endpoint=cfg.s3_endpoint,
            s3_access_key=cfg.s3_access_key,
            s3_secret_key=cfg.s3_secret_key,
            s3_bucket=cfg.s3_bucket,
            s3_secure=cfg.s3_secure,
            postgres_host=cfg.postgres_host,
            postgres_port=cfg.postgres_port,
            postgres_db=cfg.postgres_db,
            postgres_user=cfg.postgres_user,
            postgres_password=cfg.postgres_password,
            dbt_command=cfg.dbt_command,
            ge_command=cfg.ge_command,
        )
