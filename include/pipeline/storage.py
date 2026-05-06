from __future__ import annotations

import tempfile
from pathlib import Path
from urllib.request import urlretrieve

from minio import Minio
from minio.error import S3Error

from pipeline.config import PipelineConfig


def minio_client(config: PipelineConfig) -> Minio:
    endpoint = config.s3_endpoint.removeprefix("http://").removeprefix("https://")
    secure = config.s3_secure or config.s3_endpoint.startswith("https://")
    return Minio(
        endpoint,
        access_key=config.s3_access_key,
        secret_key=config.s3_secret_key,
        secure=secure,
    )


def ensure_bucket(client: Minio, bucket: str) -> None:
    if not client.bucket_exists(bucket):
        client.make_bucket(bucket)


def object_exists(client: Minio, bucket: str, key: str) -> bool:
    try:
        client.stat_object(bucket, key)
        return True
    except S3Error as exc:
        if exc.code in {"NoSuchKey", "NoSuchBucket"}:
            return False
        raise


def ingest_raw_file(config: PipelineConfig) -> dict[str, str | int | bool]:
    client = minio_client(config)
    ensure_bucket(client, config.s3_bucket)

    if object_exists(client, config.s3_bucket, config.raw_key):
        stat = client.stat_object(config.s3_bucket, config.raw_key)
        return {
            "raw_uri": config.raw_uri,
            "source_url": config.source_url,
            "source_file": config.source_file,
            "size_bytes": stat.size,
            "already_existed": True,
        }

    with tempfile.TemporaryDirectory() as temp_dir:
        local_path = Path(temp_dir) / config.source_file
        urlretrieve(config.source_url, local_path)
        client.fput_object(
            config.s3_bucket,
            config.raw_key,
            str(local_path),
            content_type="application/octet-stream",
        )
        return {
            "raw_uri": config.raw_uri,
            "source_url": config.source_url,
            "source_file": config.source_file,
            "size_bytes": local_path.stat().st_size,
            "already_existed": False,
        }


def download_raw_file(config: PipelineConfig, destination_dir: str | Path) -> Path:
    client = minio_client(config)
    local_path = Path(destination_dir) / config.source_file
    client.fget_object(config.s3_bucket, config.raw_key, str(local_path))
    return local_path
