"""Dagster software-defined assets wrapping InfraPulse PH medallion entrypoints (CAP-13)."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from infrapulse.export import export_bi_artifacts
from infrapulse.features import export_feature_snapshot
from infrapulse.ingest_dlt import ingest_raw_batch_dlt
from infrapulse.lakehouse import export_lakehouse_delta_and_iceberg
from infrapulse.refresh import refresh_sources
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
        key="source_files",
        group_name="bronze_ingestion",
        deps=(),
        description="Live sources, compared with the last export. Only weekly_refresh_job downloads them.",
    ),
    AssetSpec(
        key="raw_bettergov_dlt",
        group_name="bronze_ingestion",
        deps=("source_files",),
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
        key="bi_exports",
        group_name="serving",
        deps=("dbt_medallion_models",),
        description="Gold Parquet, CSV, and web JSON from the dbt marts. Superset reads the Parquet files.",
    ),
    AssetSpec(
        key="feature_snapshot",
        group_name="serving",
        deps=("lakehouse_delta_iceberg",),
        description="ML feature snapshot pinned to a Delta version, with its run logged to MLflow.",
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


def run_source_files() -> dict[str, Any]:
    """Download the sources if they look plausible, and say whether the pipeline must run."""
    raw_dir = _env_path("INFRAPULSE_RAW_DIR", "data/raw")
    web_dir = _env_path("INFRAPULSE_EXPORT_DIR", "data/exports") / "web"
    refreshed = refresh_sources(raw_dir, web_dir)
    if not refreshed["build_needed"]:
        shutil.copyfile(raw_dir / "refresh.json", web_dir / "refresh.json")  # No export follows to publish the check
    return refreshed


def refresh_schedule_is_on() -> bool:
    setting = os.getenv("INFRAPULSE_REFRESH_SCHEDULE", "off")
    if setting not in {"on", "off"}:
        raise ValueError(f"INFRAPULSE_REFRESH_SCHEDULE must be on or off, not {setting!r}")
    return setting == "on"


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
        enforce_sla=True,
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


def run_bi_exports(db_path: Path | None = None, export_dir: Path | None = None) -> dict[str, Any]:
    return export_bi_artifacts(
        db_path or _env_path("INFRAPULSE_DB_PATH", "data/warehouse/infrapulse.duckdb"),
        export_dir or _env_path("INFRAPULSE_EXPORT_DIR", "data/exports"),
        raw_dir=_env_path("INFRAPULSE_RAW_DIR", "data/raw"),
        require_dbt=True,
    )


def run_feature_snapshot(lakehouse_dir: Path | None = None, out_dir: Path | None = None) -> dict[str, Any]:
    lakehouse = lakehouse_dir or _env_path("INFRAPULSE_LAKEHOUSE_DIR", "data/lakehouse")
    return export_feature_snapshot(
        lakehouse / "gold" / "fact_flood_projects", out_dir or _env_path("INFRAPULSE_FEATURES_DIR", "data/features")
    ).model_dump()


def run_infra_year_partition_slice(
    infra_year: str,
    db_path: Path | None = None,
) -> dict[str, Any]:
    return materialize_infra_year_partition(
        db_path or _env_path("INFRAPULSE_DB_PATH", "data/warehouse/infrapulse.duckdb"),
        infra_year=infra_year,
    )


def build_dagster_assets() -> tuple[list[Any], list[Any], list[Any]]:
    """Build native Dagster assets, jobs, and schedules when Dagster is installed (Tier 2)."""
    import dagster as dg

    # The API opens the DuckDB file briefly to read it, which can block a writer. Every step is safe to repeat.
    retry = dg.RetryPolicy(max_retries=2, delay=5)
    infra_year_partitions = dg.StaticPartitionsDefinition(list(INFRA_YEAR_PARTITIONS))

    # No retry policy: the download retries temporary errors itself, and a large change needs a person.
    # Without an output, Dagster skips every later step, and the run still succeeds.
    @dg.asset(group_name="bronze_ingestion", output_required=False)
    def source_files():
        refreshed = run_source_files()
        if refreshed["build_needed"]:
            yield dg.Output(refreshed["run"])

    @dg.asset(group_name="bronze_ingestion", deps=[source_files], retry_policy=retry)
    def raw_bettergov_dlt() -> dict[str, Any]:
        return run_raw_bettergov_dlt()

    @dg.asset(group_name="medallion_warehouse", deps=[raw_bettergov_dlt], retry_policy=retry)
    def duckdb_awap_warehouse() -> dict[str, Any]:
        return run_duckdb_awap_warehouse()

    @dg.asset(group_name="dimensional_marts", deps=[duckdb_awap_warehouse], retry_policy=retry)
    def dbt_medallion_models() -> dict[str, Any]:
        return run_dbt_medallion_models()

    @dg.asset(group_name="open_lakehouse", deps=[dbt_medallion_models], retry_policy=retry)
    def lakehouse_delta_iceberg() -> dict[str, Any]:
        return run_lakehouse_delta_iceberg()

    @dg.asset(group_name="serving", deps=[dbt_medallion_models], retry_policy=retry)
    def bi_exports() -> dict[str, Any]:
        return run_bi_exports()

    @dg.asset(group_name="serving", deps=[lakehouse_delta_iceberg], retry_policy=retry)
    def feature_snapshot() -> dict[str, Any]:
        return run_feature_snapshot()

    @dg.asset(
        group_name="partition_backfills",
        deps=[duckdb_awap_warehouse],
        partitions_def=infra_year_partitions,
    )
    def infra_year_partition_slice(context) -> dict[str, Any]:  # Dagster cannot resolve an annotation on a local import
        return run_infra_year_partition_slice(context.partition_key)

    backfill_job = dg.define_asset_job(
        name="infra_year_backfill_job",
        selection=[infra_year_partition_slice],
        partitions_def=infra_year_partitions,
    )
    pipeline_assets = [
        raw_bettergov_dlt,
        duckdb_awap_warehouse,
        dbt_medallion_models,
        lakehouse_delta_iceberg,
        bi_exports,
        feature_snapshot,
    ]
    # One process: DuckDB allows one writer, and a process per step needs far more memory
    pipeline_job = dg.define_asset_job(
        name="medallion_pipeline_job", selection=pipeline_assets, executor_def=dg.in_process_executor
    )
    refresh_job = dg.define_asset_job(
        name="weekly_refresh_job", selection=[source_files, *pipeline_assets], executor_def=dg.in_process_executor
    )
    # DAGSTER_HOME is not on a volume, so a choice made on the Dagster page is lost with the container
    schedule = dg.ScheduleDefinition(
        name="weekly_refresh",
        job=refresh_job,
        cron_schedule="17 2 * * 1",
        execution_timezone="UTC",
        default_status=dg.DefaultScheduleStatus.RUNNING if refresh_schedule_is_on() else dg.DefaultScheduleStatus.STOPPED,
    )
    return [source_files, *pipeline_assets, infra_year_partition_slice], [pipeline_job, backfill_job, refresh_job], [schedule]
