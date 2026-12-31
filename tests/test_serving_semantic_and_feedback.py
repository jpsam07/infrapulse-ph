"""Phase B tests: dbt Gold semantic serving unification, Reverse ETL feedback, timestamps, and Delta compaction."""

from __future__ import annotations

import json
import os
import subprocess
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest
from fastapi.testclient import TestClient

from infrapulse.api import create_app
from infrapulse.export import export_bi_artifacts
from infrapulse.lakehouse import (
    compact_and_vacuum,
    export_lakehouse_delta_and_iceberg,
    read_delta_version,
)
from infrapulse.semantic import resolve_serving_relations, sync_human_review_feedback
from infrapulse.stores import build_review_store
from infrapulse.triage import ReviewResolutionRequest, TriageInput, triage_project
from infrapulse.warehouse import build_warehouse
from tests.test_milestone1 import _write_real_sample_fixture

REPO_ROOT = Path(__file__).resolve().parents[1]


def _run_dbt_build(db_path: Path) -> None:
    env = os.environ.copy()
    env["INFRAPULSE_DB_PATH"] = str(db_path.resolve())
    proc = subprocess.run(
        ["uv", "run", "dbt", "build", "--project-dir", "dbt", "--profiles-dir", "dbt"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"dbt build failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"


def test_dbt_gold_semantic_unification_and_reverse_etl_feedback(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"
    export_dir = tmp_path / "exports"
    feedback_jsonl = tmp_path / "eval" / "feedback_labels.jsonl"
    _write_real_sample_fixture(raw_dir)

    # 1. Build warehouse with dlt ingestion wired into the main pipeline contract
    summary = build_warehouse(raw_dir, db_path, batch_id="phase-b-test", use_dlt=True)
    assert summary["dlt_ingestion"] is not None
    assert summary["dlt_ingestion"]["dlt_loaded_rows"] > 0

    # Verify four standardized lifecycle timestamps exist and are populated
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        ts_row = con.execute(
            """
            SELECT
                COUNT(*) AS total,
                COUNT(ingestion_time) AS has_ing,
                COUNT(process_time) AS has_proc,
                COUNT(processing_time) AS has_procing
            FROM silver_flood_projects
            """
        ).fetchone()
        assert ts_row is not None
        assert ts_row[0] > 0
        assert ts_row[1] == ts_row[0]
        assert ts_row[2] == ts_row[0]
        assert ts_row[3] == ts_row[0]

        sample_proj = con.execute(
            """
            SELECT global_id, contract_id, region_key, project_description, type_of_work,
                   abc_php, contract_cost_php
            FROM silver_flood_projects
            ORDER BY contract_cost_php DESC
            LIMIT 1
            """
        ).fetchone()
        assert sample_proj is not None
        bronze_before = con.execute("SELECT COUNT(*) FROM bronze_flood_projects").fetchone()
        silver_before = con.execute("SELECT COUNT(*), SUM(contract_cost_php) FROM silver_flood_projects").fetchone()
    finally:
        con.close()

    gid, cid, region_key, desc, orig_type, abc_php, cost_php = sample_proj

    # 2. Enqueue and resolve a human review in SQLAlchemy OLTP ReviewStore
    review_store = build_review_store(db_path)
    triage_in = TriageInput(
        global_id=gid,
        contract_id=cid,
        region_key=region_key,
        project_description=desc,
        type_of_work=orig_type,
        abc_php=float(abc_php),
        contract_cost_php=float(cost_php),
    )
    triage_res = triage_project(triage_in)
    review_id = review_store.enqueue(triage_in, triage_res)
    resolved = review_store.resolve(
        review_id,
        ReviewResolutionRequest(
            status="overridden",
            resolved_class="dike_levee",
            reviewer_note="Verified from DPWH engineering plans",
        ),
    )
    assert resolved is not None and resolved.status == "overridden"

    # 3. Run Reverse ETL sync-feedback into DuckDB Gold overrides + feedback_labels.jsonl
    sync_receipt = sync_human_review_feedback(
        db_path,
        review_store=review_store,
        feedback_jsonl_path=feedback_jsonl,
    )
    assert sync_receipt["synced_reviews"] == 1
    assert feedback_jsonl.is_file()
    lines = [json.loads(line) for line in feedback_jsonl.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) == 1
    assert lines[0]["resolved_class"] == "dike_levee"
    assert lines[0]["contract_id"] == cid

    # Bronze and Silver must remain untouched (immutable provenance)
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        assert con.execute("SELECT COUNT(*) FROM bronze_flood_projects").fetchone() == bronze_before
        assert con.execute("SELECT COUNT(*), SUM(contract_cost_php) FROM silver_flood_projects").fetchone() == silver_before
    finally:
        con.close()

    # 4. Run dbt build to materialize obt_flood_control_serving and gold_verified_work_type_overrides
    _run_dbt_build(db_path)

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        relations = resolve_serving_relations(con, require_dbt=True)
        assert relations["semantic_source"] == "dbt_gold_marts"
        obt_row = con.execute(
            """
            SELECT verified_work_type, effective_work_type, has_human_override
            FROM main_dbt_marts.obt_flood_control_serving
            WHERE global_id = ?
            """,
            [gid],
        ).fetchone()
        assert obt_row == ("dike_levee", "dike_levee", True)
        dbt_regional_cost = con.execute(
            "SELECT ROUND(SUM(total_contract_cost_php), 2) FROM main_dbt_marts.mart_regional_summary"
        ).fetchone()
    finally:
        con.close()

    # 5. Cutover verification: export_bi_artifacts reads governed dbt Gold marts
    exp_receipt = export_bi_artifacts(db_path, export_dir, raw_dir=raw_dir, require_dbt=True)
    assert exp_receipt["semantic_source"] == "dbt_gold_marts"
    assert exp_receipt["parquet_gold_obt"] is not None
    assert Path(exp_receipt["parquet_gold_obt"]).is_file()

    summary_json = json.loads((export_dir / "web" / "summary.json").read_text(encoding="utf-8"))
    assert summary_json["semantic_source"] == "dbt_gold_marts"
    assert dbt_regional_cost is not None
    assert round(summary_json["totals"]["total_contract_cost_php"], 2) == float(dbt_regional_cost[0])

    # 6. Cutover verification: FastAPI endpoints read governed dbt Gold marts and expose overrides
    app = create_app(db_path=db_path, review_store=review_store)
    client = TestClient(app)

    ready_resp = client.get("/ready")
    assert ready_resp.status_code == 200
    assert ready_resp.json()["semantic_source"] == "dbt_gold_marts"

    reg_resp = client.get("/api/v1/kpis/regional")
    assert reg_resp.status_code == 200
    assert reg_resp.json()["semantic_source"] == "dbt_gold_marts"

    proj_resp = client.get(f"/api/v1/projects?q={cid}")
    assert proj_resp.status_code == 200
    proj_payload = proj_resp.json()
    assert proj_payload["semantic_source"] == "dbt_gold_marts"
    matched = [item for item in proj_payload["items"] if item["global_id"] == gid]
    assert len(matched) == 1
    assert matched[0]["has_human_override"] is True
    assert matched[0]["verified_work_type"] == "dike_levee"
    assert matched[0]["effective_work_type"] == "dike_levee"


def test_export_bi_require_dbt_fails_without_dbt_marts(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"
    export_dir = tmp_path / "exports"
    _write_real_sample_fixture(raw_dir)
    build_warehouse(raw_dir, db_path, batch_id="no-dbt")

    with pytest.raises(RuntimeError, match="Governed dbt Gold marts are missing"):
        export_bi_artifacts(db_path, export_dir, raw_dir=raw_dir, require_dbt=True)


def test_delta_compact_and_vacuum_preserves_centavo_totals(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"
    lakehouse_dir = tmp_path / "lakehouse"
    _write_real_sample_fixture(raw_dir)

    build_warehouse(raw_dir, db_path, batch_id="cmp-1")
    export_lakehouse_delta_and_iceberg(db_path, lakehouse_dir, export_iceberg=False)
    # Second commit to produce historical version files eligible for compaction/vacuum
    export_lakehouse_delta_and_iceberg(db_path, lakehouse_dir, export_iceberg=False)

    gold_fact_delta = lakehouse_dir / "gold" / "fact_flood_projects"
    cols_before, rows_before = read_delta_version(gold_fact_delta)
    cost_idx = cols_before.index("contract_cost_php")
    total_before = sum(Decimal(str(r[cost_idx])) for r in rows_before)

    receipt = compact_and_vacuum(
        gold_fact_delta,
        retention_hours=0,
        enforce_retention_duration=False,
        dry_run=False,
    )
    assert receipt["version_after"] >= receipt["version_before"]

    cols_after, rows_after = read_delta_version(gold_fact_delta)
    assert cols_after == cols_before
    assert len(rows_after) == len(rows_before)
    total_after = sum(Decimal(str(r[cost_idx])) for r in rows_after)
    assert total_after == total_before
