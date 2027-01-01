"""Versioned ML feature snapshots pinned to Delta Lake versions with MLflow OSS logging (ADR-0011)."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import os
import time
import uuid
from pathlib import Path
from typing import Any, Literal

import duckdb
import httpx
from deltalake import DeltaTable
from pydantic import BaseModel

logger = logging.getLogger(__name__)

DEFAULT_MLFLOW_EXPERIMENT = "infrapulse-ph-applied-ai"


class FeatureSnapshotReceipt(BaseModel):
    """Immutable receipt for a Delta-pinned ML feature/training snapshot."""

    snapshot_id: str
    created_at_utc: str
    delta_table_path: str
    delta_table_version: int
    snapshot_parquet_path: str
    manifest_path: str
    sha256: str
    row_count: int
    feature_columns: list[str]
    mlflow_run_id: str
    mlflow_mode: Literal["mlflow_http", "offline_jsonl"]
    mlflow_receipt_path: str


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _sql_quote(path: Path) -> str:
    return "'" + str(path.resolve()).replace("'", "''") + "'"


def log_mlflow_run(
    *,
    experiment_name: str = DEFAULT_MLFLOW_EXPERIMENT,
    params: dict[str, str],
    metrics: dict[str, float],
    tags: dict[str, str] | None = None,
    receipt_path: Path = Path("data/mlflow/runs.jsonl"),
    tracking_uri: str | None = None,
) -> dict[str, Any]:
    """Log an experiment run to MLflow OSS HTTP API when configured, with Tier 1 offline JSONL receipt."""
    uri = (tracking_uri if tracking_uri is not None else os.getenv("MLFLOW_TRACKING_URI", "")).strip().rstrip("/")
    run_id = f"local-{uuid.uuid4().hex[:16]}"
    mode: Literal["mlflow_http", "offline_jsonl"] = "offline_jsonl"

    if uri:
        try:
            with httpx.Client(timeout=3.0) as client:
                exp_id = "0"
                exp_resp = client.get(
                    f"{uri}/api/2.0/mlflow/experiments/get-by-name",
                    params={"experiment_name": experiment_name},
                )
                if exp_resp.status_code == 200:
                    exp_id = str(exp_resp.json()["experiment"]["experiment_id"])
                else:
                    create_exp = client.post(
                        f"{uri}/api/2.0/mlflow/experiments/create",
                        json={"name": experiment_name},
                    )
                    if create_exp.status_code == 200:
                        exp_id = str(create_exp.json()["experiment_id"])

                now_ms = int(time.time() * 1000)
                run_resp = client.post(
                    f"{uri}/api/2.0/mlflow/runs/create",
                    json={"experiment_id": exp_id, "start_time": now_ms},
                )
                run_resp.raise_for_status()
                run_id = str(run_resp.json()["run"]["info"]["run_id"])

                client.post(
                    f"{uri}/api/2.0/mlflow/runs/log-batch",
                    json={
                        "run_id": run_id,
                        "params": [{"key": k, "value": str(v)} for k, v in params.items()],
                        "metrics": [
                            {"key": k, "value": float(v), "timestamp": now_ms, "step": 0}
                            for k, v in metrics.items()
                        ],
                        "tags": [{"key": k, "value": str(v)} for k, v in (tags or {}).items()],
                    },
                ).raise_for_status()
                client.post(
                    f"{uri}/api/2.0/mlflow/runs/update",
                    json={"run_id": run_id, "status": "FINISHED", "end_time": int(time.time() * 1000)},
                ).raise_for_status()
                mode = "mlflow_http"
        except Exception as exc:
            # A missing tracking server must not fail the build. The message can hold credentials, so log only the type.
            logger.warning("MLflow is configured but did not record the run (%s). Kept a local receipt.", type(exc).__name__)
            mode = "offline_jsonl"

    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "logged_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "run_id": run_id,
        "mode": mode,
        "experiment_name": experiment_name,
        "tracking_uri": uri or None,
        "params": params,
        "metrics": metrics,
        "tags": tags or {},
    }
    with receipt_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")
    return record


def export_feature_snapshot(
    delta_table_path: Path,
    out_dir: Path,
    *,
    delta_version: int | None = None,
    mlflow_receipt_path: Path | None = None,
    tracking_uri: str | None = None,
    extra_metrics: dict[str, float] | None = None,
) -> FeatureSnapshotReceipt:
    """Export a versioned Parquet feature snapshot pinned to an exact Delta Lake table version."""
    dt_table = DeltaTable(str(delta_table_path), version=delta_version)
    resolved_version = int(dt_table.version())
    active_files = dt_table.file_uris()
    if not active_files:
        raise ValueError(f"Delta table at {delta_table_path} (version {resolved_version}) has no active Parquet files.")

    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_pq = out_dir / f".tmp_features_v{resolved_version}_{uuid.uuid4().hex[:8]}.parquet"

    con = duckdb.connect()
    try:
        cols_desc = con.execute("SELECT * FROM read_parquet(?) LIMIT 0", [active_files]).description or []
        available = {d[0] for d in cols_desc}

        select_exprs: list[str] = [f"{resolved_version} AS delta_table_version"]
        for col in (
            "contract_id",
            "global_id",
            "region_key",
            "infra_year",
            "type_of_work",
            "contractor_key",
            "contractor_clean",
            "is_joint_venture",
            "abc_php",
            "contract_cost_php",
            "budget_variance_pct",
            "start_date",
            "completion_date_original",
            "schedule_variance_days",
            "has_psgc_region_mismatch",
            "has_missing_municipality",
        ):
            if col in available:
                select_exprs.append(col)

        if "start_date" in available:
            select_exprs.append("EXTRACT(MONTH FROM start_date)::INTEGER AS start_month")
        if "start_date" in available and "completion_date_original" in available:
            select_exprs.append(
                "DATEDIFF('day', start_date, completion_date_original)::INTEGER AS planned_duration_days"
            )
        if "contract_cost_php" in available and "abc_php" in available:
            select_exprs.append("(CAST(contract_cost_php AS DOUBLE) > CAST(abc_php AS DOUBLE)) AS cost_exceeds_abc")
        if "contract_cost_php" in available:
            select_exprs.append(
                "LN(1.0 + GREATEST(COALESCE(CAST(contract_cost_php AS DOUBLE), 0.0), 0.0)) AS log_contract_cost"
            )

        order_clause = "ORDER BY contract_id ASC" if "contract_id" in available else ""
        files_sql = ", ".join("'" + u.replace("'", "''") + "'" for u in active_files)
        query = f"SELECT {', '.join(select_exprs)} FROM read_parquet([{files_sql}]) {order_clause}"
        con.execute(f"CREATE TEMP VIEW v_feature_export AS {query}")
        con.execute(f"COPY v_feature_export TO {_sql_quote(tmp_pq)} (FORMAT PARQUET)")

        row_count_row = con.execute("SELECT COUNT(*) FROM v_feature_export").fetchone()
        row_count = int(row_count_row[0]) if row_count_row else 0
        out_cols = [
            d[0] for d in (con.execute("SELECT * FROM v_feature_export LIMIT 0").description or [])
        ]
    finally:
        con.close()

    digest = _sha256_file(tmp_pq)
    snapshot_id = f"feat-v{resolved_version}-{digest[:10]}"
    final_pq = out_dir / f"{snapshot_id}.parquet"
    tmp_pq.replace(final_pq)

    receipt_jsonl = mlflow_receipt_path or (out_dir / "mlflow_runs.jsonl")
    run_metrics: dict[str, float] = {
        "row_count": float(row_count),
        "feature_column_count": float(len(out_cols)),
        "delta_table_version": float(resolved_version),
    }
    if extra_metrics:
        run_metrics.update({k: float(v) for k, v in extra_metrics.items()})

    mlflow_record = log_mlflow_run(
        params={
            "snapshot_id": snapshot_id,
            "delta_table_path": str(delta_table_path),
            "delta_table_version": str(resolved_version),
            "parquet_sha256": digest,
        },
        metrics=run_metrics,
        tags={
            "layer": "gold_features",
            "capability": "CAP-15",
        },
        receipt_path=receipt_jsonl,
        tracking_uri=tracking_uri,
    )

    manifest_path = out_dir / f"{snapshot_id}.manifest.json"
    receipt = FeatureSnapshotReceipt(
        snapshot_id=snapshot_id,
        created_at_utc=dt.datetime.now(dt.UTC).isoformat(),
        delta_table_path=str(delta_table_path),
        delta_table_version=resolved_version,
        snapshot_parquet_path=str(final_pq),
        manifest_path=str(manifest_path),
        sha256=digest,
        row_count=row_count,
        feature_columns=out_cols,
        mlflow_run_id=str(mlflow_record["run_id"]),
        mlflow_mode=mlflow_record["mode"],
        mlflow_receipt_path=str(receipt_jsonl),
    )
    manifest_path.write_text(receipt.model_dump_json(indent=2), encoding="utf-8")
    return receipt
