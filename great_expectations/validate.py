"""Run local data quality checks and persist validation artifacts.

The project intentionally keeps this runner small and SQL-first so Airflow can
fail fast without depending on Great Expectations' changing Python APIs. The
expectation suite is stored in a Great Expectations-style JSON file and the
outputs are written under great_expectations/validation_results.
"""

from __future__ import annotations

import json
import os
import sys
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
SUITE_PATH = BASE_DIR / "expectation_suites" / "nyc_taxi_quality.json"
RESULTS_DIR = BASE_DIR / "validation_results"


def env(name: str, default: str) -> str:
    return os.getenv(name, default)


DB_CONFIG = {
    "host": env("POSTGRES_HOST", "postgres"),
    "port": int(env("POSTGRES_PORT", "5432")),
    "dbname": env("POSTGRES_DB", "lakehouse"),
    "user": env("POSTGRES_USER", "lakehouse"),
    "password": env("POSTGRES_PASSWORD", "lakehouse"),
}


def get_connection():
    try:
        import psycopg2

        return psycopg2.connect(**DB_CONFIG)
    except ImportError:
        try:
            import psycopg

            return psycopg.connect(**DB_CONFIG)
        except ImportError as exc:
            raise RuntimeError(
                "Install psycopg2-binary or psycopg in the Great Expectations container."
            ) from exc


def quote_ident(value: str) -> str:
    if not value.replace("_", "").isalnum():
        raise ValueError(f"Unsafe SQL identifier: {value}")
    return f'"{value}"'


def table_name(schema: str, table: str) -> str:
    return f"{quote_ident(schema)}.{quote_ident(table)}"


def fetch_scalar(cursor, sql: str, params: tuple[Any, ...] = ()) -> Any:
    cursor.execute(sql, params)
    row = cursor.fetchone()
    return row[0] if row else None


def table_exists(cursor, schema: str, table: str) -> bool:
    count = fetch_scalar(
        cursor,
        """
        select count(*)
        from information_schema.tables
        where table_schema = %s and table_name = %s
        """,
        (schema, table),
    )
    return count == 1


def column_set(cursor, schema: str, table: str) -> set[str]:
    cursor.execute(
        """
        select column_name
        from information_schema.columns
        where table_schema = %s and table_name = %s
        """,
        (schema, table),
    )
    return {row[0] for row in cursor.fetchall()}


def run_check(cursor, schema: str, table: str, check: dict[str, Any]) -> dict[str, Any]:
    qualified = table_name(schema, table)
    check_type = check["type"]

    if check_type == "required_columns":
        existing = column_set(cursor, schema, table)
        missing = [column for column in check["columns"] if column not in existing]
        return {
            "name": check["name"],
            "type": check_type,
            "success": not missing,
            "observed": {"missing_columns": missing},
        }

    if check_type == "not_null":
        column = quote_ident(check["column"])
        failures = fetch_scalar(cursor, f"select count(*) from {qualified} where {column} is null")
        return {
            "name": check["name"],
            "type": check_type,
            "success": failures == 0,
            "observed": {"null_count": failures},
        }

    if check_type == "range":
        column = quote_ident(check["column"])
        clauses: list[str] = []
        params: list[Any] = []
        if "min" in check:
            clauses.append(f"{column} < %s")
            params.append(check["min"])
        if "max" in check:
            clauses.append(f"{column} > %s")
            params.append(check["max"])
        predicate = f"{column} is not null and ({' or '.join(clauses)})"
        failures = fetch_scalar(
            cursor,
            f"select count(*) from {qualified} where {predicate}",
            tuple(params),
        )
        observed_min = fetch_scalar(cursor, f"select min({column}) from {qualified}")
        observed_max = fetch_scalar(cursor, f"select max({column}) from {qualified}")
        return {
            "name": check["name"],
            "type": check_type,
            "success": failures == 0,
            "observed": {
                "unexpected_count": failures,
                "min": str(observed_min) if observed_min is not None else None,
                "max": str(observed_max) if observed_max is not None else None,
            },
        }

    if check_type == "unique_key":
        columns = [quote_ident(column) for column in check["columns"]]
        key_expr = ", ".join(columns)
        duplicate_groups = fetch_scalar(
            cursor,
            f"""
            select count(*)
            from (
                select {key_expr}
                from {qualified}
                group by {key_expr}
                having count(*) > 1
            ) duplicates
            """,
        )
        return {
            "name": check["name"],
            "type": check_type,
            "success": duplicate_groups == 0,
            "observed": {"duplicate_key_count": duplicate_groups},
        }

    raise ValueError(f"Unsupported check type: {check_type}")


def run_suite(cursor, suite: dict[str, Any]) -> dict[str, Any]:
    schema = env(suite["schema_env"], suite["default_schema"])
    table = env(suite["table_env"], suite["default_table"])
    started_at = datetime.now(timezone.utc).isoformat()

    result: dict[str, Any] = {
        "suite_name": suite["name"],
        "schema": schema,
        "table": table,
        "critical": suite.get("critical", True),
        "started_at": started_at,
        "checks": [],
        "success": True,
    }

    if not table_exists(cursor, schema, table):
        result["success"] = False
        result["checks"].append(
            {
                "name": "table_exists",
                "type": "table_exists",
                "success": False,
                "observed": {"schema": schema, "table": table},
            }
        )
        result["finished_at"] = datetime.now(timezone.utc).isoformat()
        return result

    for check in suite["checks"]:
        check_result = run_check(cursor, schema, table, check)
        result["checks"].append(check_result)
        result["success"] = result["success"] and check_result["success"]

    result["finished_at"] = datetime.now(timezone.utc).isoformat()
    return result


def write_markdown_summary(path: Path, payload: dict[str, Any]) -> None:
    lines = [
        "# Great Expectations Validation Summary",
        "",
        f"- run_id: `{payload['run_id']}`",
        f"- success: `{payload['success']}`",
        f"- generated_at: `{payload['generated_at']}`",
        "",
        "| suite | table | success | failed checks |",
        "| --- | --- | --- | --- |",
    ]
    for suite in payload["suites"]:
        failed = [check["name"] for check in suite["checks"] if not check["success"]]
        failed_text = ", ".join(failed) if failed else ""
        lines.append(
            f"| {suite['suite_name']} | {suite['schema']}.{suite['table']} | "
            f"{suite['success']} | {failed_text} |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    suites = json.loads(SUITE_PATH.read_text(encoding="utf-8"))["suites"]
    run_id = env("PIPELINE_RUN_ID", str(uuid.uuid4()))
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    with closing(get_connection()) as conn:
        with closing(conn.cursor()) as cursor:
            suite_results = [run_suite(cursor, suite) for suite in suites]

    success = all(result["success"] or not result["critical"] for result in suite_results)
    payload = {
        "run_id": run_id,
        "success": success,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "database": {
            "host": DB_CONFIG["host"],
            "port": DB_CONFIG["port"],
            "dbname": DB_CONFIG["dbname"],
        },
        "suites": suite_results,
    }

    json_path = RESULTS_DIR / f"{run_id}.json"
    summary_path = RESULTS_DIR / f"{run_id}.md"
    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    write_markdown_summary(summary_path, payload)

    print(f"Validation result: {'PASS' if success else 'FAIL'}")
    print(f"JSON: {json_path}")
    print(f"Summary: {summary_path}")
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
