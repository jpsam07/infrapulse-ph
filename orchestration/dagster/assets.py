"""Dagster software-defined assets wrapping InfraPulse PH medallion entrypoints (CAP-13)."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from infrapulse.ingest_dlt import ingest_raw_batch_dlt
from infrapulse.lakehouse import export_lakehouse_delta_and_iceberg
from infrapulse.warehouse import build_warehouse
from orchestration.dagster.partitions import INFRA_YEAR_PARTITIONS, materialize_infra_year_partition


@dataclass(frozen=True)
class AssetSpec:
    """Portable asset metadata shared between Dagster runtime and offline graph tests."""

    key: str
    group_name: str
    deps: tuple[str, ...]
    description: str
    partitioned_by: str | None = None


ASSET_GRAPH_SPEC: tuple[AssetSpec, ...] = (
    AssetSpec(
        key="raw_bettergov_dlt",
        group_name="bronze_ingestion",
        deps=(),
        description="Incremental dlt merge ingestion of BetterGov DPWH flood-control CSV with 429 backoff and DLQ.",
    ),
    AssetSpec(
        key="duckdb_awap_warehouse",
        group_name="medallion_warehouse",
        deps=("raw_bettergov_dlt",),
        description="Exact DECIMAL(18,2) DuckDB Bronze/Silver/Gold build with centavo reconciliation, AWAP swap, and OpenLineage.",
    ),
    AssetSpec(
        key="dbt_medallion_models",
        group_name="dimensional_marts",
        deps=("duckdb_awap_warehouse",),
        description="dbt-duckdb staging, SCD Type 2 dimensions, cumulative contractor marts, and 46 schema/singular tests.",
    ),
    AssetSpec(
        key="lakehouse_delta_iceberg",
        group_name="open_lakehouse",
        deps=("dbt_medallion_models",),
        description="Zero-JVM delta-rs Delta Lake ACID tables with Apache XTable / Iceberg v2 zero-duplication metadata export.",
    ),
    AssetSpec(
        key="infra_year_partition_slice",
        group_name="partition_backfills",
        deps=("duckdb_awap_warehouse",),
        description="Static infra_year (2018-2025) partition backfill slice producing exact DECIMAL(18,2) receipts.",
        partitioned_by="infra_year",
    ),
)


def _env_path(var_name: str, default: str) -> Path:
    return Path(os.getenv(var_name, default))


def run_raw_bettergov_dlt(
    raw_dir: Path | None = None,
    db_path: Path | None = None,
    batch_id: str | None = None,
) -> dict[str, Any]:
    return ingest_raw_batch_dlt(
        raw_dir or _env_path("INFRAPULSE_RAW_DIR", "data/raw"),
        db_path or _env_path("INFRAPULSE_DB_PATH", "data/warehouse/infrapulse.duckdb"),
        batch_id=batch_id,
    )


def run_duckdb_awap_warehouse(
    raw_dir: Path | None = None,
    db_path: Path | None = None,
    openlineage_path: Path | None = None,
    batch_id: str | None = None,
) -> dict[str, Any]:
    return build_warehouse(
        raw_dir or _env_path("INFRAPULSE_RAW_DIR", "data/raw"),
        db_path or _env_path("INFRAPULSE_DB_PATH", "data/warehouse/infrapulse.duckdb"),
        batch_id=batch_id,
        openlineage_path=openlineage_path or _env_path("INFRAPULSE_LINEAGE_PATH", "data/lineage/openlineage_events.jsonl"),
    )


def run_dbt_medallion_models(project_dir: Path | None = None) -> dict[str, Any]:
    dbt_dir = project_dir or Path("dbt")
    proc = subprocess.run(
        ["dbt", "build", "--project-dir", str(dbt_dir), "--profiles-dir", str(dbt_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"dbt build failed (exit {proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    return {"status": "PASSED", "project_dir": str(dbt_dir)}


def run_lakehouse_delta_iceberg(
    db_path: Path | None = None,
    lakehouse_dir: Path | None = None,
) -> dict[str, Any]:
    return export_lakehouse_delta_and_iceberg(
        db_path or _env_path("INFRAPULSE_DB_PATH", "data/warehouse/infrapulse.duckdb"),
        lakehouse_dir or _env_path("INFRAPULSE_LAKEHOUSE_DIR", "data/lakehouse"),
        export_iceberg=True,
    )


def run_infra_year_partition_slice(
    infra_year: str,
    db_path: Path | None = None,
) -> dict[str, Any]:
    return materialize_infra_year_partition(
        db_path or _env_path("INFRAPULSE_DB_PATH", "data/warehouse/infrapulse.duckdb"),
        infra_year=infra_year,
    )


def build_dagster_assets() -> tuple[list[Any], Any]:
    """Build native Dagster asset objects when Dagster is installed (Tier 2)."""
    import dagster as dg

    infra_year_partitions = dg.StaticPartitionsDefinition(list(INFRA_YEAR_PARTITIONS))

    @dg.asset(group_name="bronze_ingestion")
    def raw_bettergov_dlt() -> dict[str, Any]:
        return run_raw_bettergov_dlt()

    @dg.asset(group_name="medallion_warehouse", deps=[raw_bettergov_dlt])
    def duckdb_awap_warehouse() -> dict[str, Any]:
        return run_duckdb_awap_warehouse()

    @dg.asset(group_name="dimensional_marts", deps=[duckdb_awap_warehouse])
    def dbt_medallion_models() -> dict[str, Any]:
        return run_dbt_medallion_models()

    @dg.asset(group_name="open_lakehouse", deps=[dbt_medallion_models])
    def lakehouse_delta_iceberg() -> dict[str, Any]:
        return run_lakehouse_delta_iceberg()

    @dg.asset(
        group_name="partition_backfills",
        deps=[duckdb_awap_warehouse],
        partitions_def=infra_year_partitions,
    )
    def infra_year_partition_slice(context: dg.AssetExecutionContext) -> dict[str, Any]:
        return run_infra_year_partition_slice(context.partition_key)

    backfill_job = dg.define_asset_job(
        name="infra_year_backfill_job",
        selection=[infra_year_partition_slice],
        partitions_def=infra_year_partitions,
    )
    return (
        [
            raw_bettergov_dlt,
            duckdb_awap_warehouse,
            dbt_medallion_models,
            lakehouse_delta_iceberg,
            infra_year_partition_slice,
        ],
        backfill_job,
    )
