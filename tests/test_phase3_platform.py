"""Phase 3 tests: Pydantic contracts, schema drift, DQ SLA gates, HHI, BI exports, and dbt models."""

from __future__ import annotations

import csv
import json
import os
import subprocess
from pathlib import Path

import duckdb
import pytest
from pydantic import ValidationError

from infrapulse.contracts import (
    DQSlaThresholds,
    DQSlaViolationError,
    ProvenanceManifest,
    SchemaDriftError,
    evaluate_dq_sla,
    validate_csv_schema,
)
from infrapulse.export import export_bi_artifacts
from infrapulse.warehouse import build_warehouse
from tests.test_milestone1 import _write_real_sample_fixture


def test_provenance_manifest_contract_validates_and_rejects_bad_hash() -> None:
    good = {
        "fetched_at_utc": "2026-12-28T07:33:08+00:00",
        "sources": {
            "bettergov_flood_control.csv": {
                "url": "https://example.org/data.csv",
                "license": "MIT",
                "sha256": "a" * 64,
                "bytes": 1200,
                "records": 10,
            }
        },
    }
    manifest = ProvenanceManifest.model_validate(good)
    assert "psgc_regions.json" in manifest.missing_required_sources()

    bad = json.loads(json.dumps(good))
    bad["sources"]["bettergov_flood_control.csv"]["sha256"] = "not-a-valid-sha256"
    with pytest.raises(ValidationError):
        ProvenanceManifest.model_validate(bad)


def test_schema_drift_raises_before_bronze_load(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    _write_real_sample_fixture(raw_dir)

    # Drop required ContractCost column to simulate upstream schema drift
    broken_csv = raw_dir / "bettergov_flood_control.csv"
    with broken_csv.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["GlobalID", "ContractID", "Region"])
        w.writerow(["gid-1", "cid-1", "NCR"])

    with pytest.raises(SchemaDriftError, match="ContractCost"):
        build_warehouse(raw_dir, db_path, batch_id="drift-batch")

    with pytest.raises(SchemaDriftError):
        validate_csv_schema(["GlobalID", "Region"])


def test_dq_sla_gate_warn_and_fail_enforcement(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    _write_real_sample_fixture(raw_dir)

    # Fixture has 3/5 quarantined rows (60% > 5% limit) -> FAIL under enforce_sla=True
    with pytest.raises(DQSlaViolationError, match="quarantine_rate_pct"):
        build_warehouse(raw_dir, db_path, batch_id="strict-batch", enforce_sla=True)

    # Verify meta_pipeline_runs and meta_dq_runs recorded the failure cleanly
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        run_status, sla_status = con.execute(
            "SELECT status, sla_status FROM meta_pipeline_runs WHERE batch_id = 'strict-batch'"
        ).fetchone()
        assert run_status == "FAILED"
        assert sla_status == "FAIL"

        dq_row = con.execute(
            "SELECT quarantine_rate_pct, sla_status FROM meta_dq_runs WHERE batch_id = 'strict-batch'"
        ).fetchone()
        assert dq_row == (60.0, "FAIL")
    finally:
        con.close()

    # Pure evaluator PASS and WARN checks
    eval_pass = evaluate_dq_sla(
        bronze_rows=100,
        silver_rows=99,
        quarantined_rows=1,
        psgc_mismatch_count=1,
        missing_municipality_count=2,
        cost_exceeds_abc_count=5,
        thresholds=DQSlaThresholds(),
    )
    assert eval_pass.status == "PASS"

    eval_warn = evaluate_dq_sla(
        bronze_rows=100,
        silver_rows=99,
        quarantined_rows=1,
        psgc_mismatch_count=5,
        missing_municipality_count=2,
        cost_exceeds_abc_count=15,
        thresholds=DQSlaThresholds(),
    )
    assert eval_warn.status == "WARN"
    assert len(eval_warn.warnings) == 2


def test_export_bi_artifacts_hhi_and_dbt_build(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    export_dir = tmp_path / "exports"
    _write_real_sample_fixture(raw_dir)

    # An older stored batch must not inflate the exported rule counts
    build_warehouse(raw_dir, db_path, batch_id="older-batch")
    summary = build_warehouse(raw_dir, db_path, batch_id="export-batch")
    assert summary["sql_assertions"]["all_passed"] is True

    # Verify contractor HHI and quarantine_projects view
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        hhi_rows = con.execute(
            "SELECT contractor_clean, spend_share_pct, national_hhi FROM v_kpi_contractor_concentration"
        ).fetchall()
        assert len(hhi_rows) == 2
        assert hhi_rows[0][2] > 5000.0  # Two contractors -> high HHI (> 5000)

        q_count = con.execute(
            "SELECT COUNT(*) FROM quarantine_projects WHERE batch_id = 'export-batch'"
        ).fetchone()[0]
        assert q_count == 3
    finally:
        con.close()

    # Run BI export (Parquet + CSV + compact web JSON + column lineage)
    exp = export_bi_artifacts(db_path, export_dir, raw_dir=raw_dir)
    assert exp["web_projects_exported"] == 2
    assert (export_dir / "bronze" / "bronze_flood_projects.parquet").is_file()
    assert list((export_dir / "silver" / "silver_flood_projects").rglob("*.parquet"))
    assert list((export_dir / "gold" / "fact_flood_projects").rglob("*.parquet"))
    assert (export_dir / "csv" / "v_kpi_regional_summary.csv").is_file()
    assert (export_dir / "csv" / "meta_dq_runs.csv").is_file()
    assert (export_dir / "lineage_manifest.json").is_file()

    web_summary = json.loads((export_dir / "web" / "summary.json").read_text(encoding="utf-8"))
    assert web_summary["totals"]["project_count"] == 2
    assert web_summary["totals"]["national_hhi"] > 5000.0

    web_dq = json.loads((export_dir / "web" / "dq.json").read_text(encoding="utf-8"))
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        latest_findings = con.execute(
            "SELECT COUNT(*) FROM dq_findings WHERE batch_id = 'export-batch'"
        ).fetchone()[0]
        all_findings = con.execute("SELECT COUNT(*) FROM dq_findings").fetchone()[0]
    finally:
        con.close()
    assert sum(r["count"] for r in web_dq["rule_counts"]) == latest_findings < all_findings
    assert {r["batch_id"] for r in web_dq["quarantine_sample"]} == {"export-batch"}

    # Run dbt build + dbt test offline against the temporary fixture DuckDB
    repo_root = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["INFRAPULSE_DB_PATH"] = str(db_path)
    proc = subprocess.run(
        [
            "uv",
            "run",
            "dbt",
            "build",
            "--project-dir",
            str(repo_root / "dbt"),
            "--profiles-dir",
            str(repo_root / "dbt"),
        ],
        cwd=str(repo_root),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"dbt build failed:\n{proc.stdout}\n{proc.stderr}"
