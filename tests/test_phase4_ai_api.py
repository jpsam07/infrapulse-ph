"""Phase 4 tests: 150-row AI eval regression, HITL escalation, and FastAPI /api/v1 integration."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from infrapulse.api import create_app, export_openapi_schema
from infrapulse.eval import (
    DEFAULT_BASELINE_PATH,
    DEFAULT_EVAL_SET,
    check_eval_regression,
    load_eval_dataset,
    run_evaluation,
)
from infrapulse.triage import TriageInput, triage_project
from infrapulse.warehouse import build_warehouse
from tests.test_milestone1 import _write_real_sample_fixture


def test_eval_dataset_is_stratified_150_real_rows() -> None:
    rows = load_eval_dataset(DEFAULT_EVAL_SET)
    assert len(rows) == 150
    classes = {r["gold_label"] for r in rows}
    assert len(classes) == 6
    for cls in classes:
        assert sum(1 for r in rows if r["gold_label"] == cls) == 25


def test_offline_eval_and_regression_gate() -> None:
    report = run_evaluation(DEFAULT_EVAL_SET, provider="offline")
    assert report["total_samples"] == 150
    assert report["macro_f1"] >= 0.85
    assert report["weighted_f1"] >= 0.85
    assert report["escalation_count"] > 0

    regression = check_eval_regression(report, baseline_path=DEFAULT_BASELINE_PATH)
    assert regression["passed"] is True
    assert regression["macro_f1_delta"] >= -0.01


def test_four_trigger_hitl_escalation_rules() -> None:
    # 1. Clean clear revetment under PHP 100M -> no review needed
    clean = triage_project(
        TriageInput(
            project_description="Construction of Concrete Revetment along Marikina River",
            type_of_work="Construction of Revetment",
            abc_php=20_000_000.0,
            contract_cost_php=19_500_000.0,
            has_psgc_region_mismatch=False,
        )
    )
    assert clean.predicted_class == "floodwall_revetment"
    assert clean.needs_human_review is False

    # 2. Ambiguous + PSGC mismatch + cost over ABC + >= PHP 100M -> all 4 triggers fire
    risky = triage_project(
        TriageInput(
            project_description="Construction of Flood Mitigation Structure, Phase II",
            type_of_work="Construction of Flood Mitigation Structure",
            abc_php=100_000_000.0,
            contract_cost_php=115_000_000.0,
            has_psgc_region_mismatch=True,
        )
    )
    assert risky.predicted_class == "multi_scope_unclear"
    assert risky.needs_human_review is True
    assert len(risky.escalation_reasons) == 4


def test_fastapi_endpoints_rfc7807_and_review_workflow(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    _write_real_sample_fixture(raw_dir)
    build_warehouse(raw_dir, db_path, batch_id="api-test-batch")

    client = TestClient(create_app(db_path=db_path))

    # Health & readiness
    assert client.get("/health").status_code == 200
    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["regions"] == 1

    # KPIs
    reg = client.get("/api/v1/kpis/regional")
    assert reg.status_code == 200
    assert reg.json()["count"] == 1

    contractors = client.get("/api/v1/kpis/contractors")
    assert contractors.status_code == 200
    assert contractors.json()["national_hhi"] > 5000.0

    rain = client.get("/api/v1/kpis/rainfall-vs-spend")
    assert rain.status_code == 200
    assert rain.json()["count"] == 1

    # Projects filtering & pagination
    proj = client.get("/api/v1/projects", params={"has_psgc_mismatch": "true"})
    assert proj.status_code == 200
    assert proj.json()["total"] == 1

    # DQ endpoints
    dq_runs = client.get("/api/v1/dq/runs")
    assert dq_runs.status_code == 200
    assert dq_runs.json()["count"] >= 1

    quarantine = client.get("/api/v1/dq/quarantine")
    assert quarantine.status_code == 200
    assert quarantine.json()["total"] == 3

    # Triage + enqueue into human_review_queue + resolve via PATCH
    triage_resp = client.post(
        "/api/v1/triage",
        json={
            "global_id": "mismatch-bukidnon-001",
            "contract_id": "24EF0099",
            "region_key": "Region IV-B",
            "project_description": "Construction of Flood Mitigation Structure, Aramaywan",
            "abc_php": 30_000_000.0,
            "contract_cost_php": 31_000_000.0,
            "has_psgc_region_mismatch": True,
            "enqueue_if_needed": True,
        },
    )
    assert triage_resp.status_code == 200
    triage_data = triage_resp.json()
    assert triage_data["needs_human_review"] is True
    review_id = triage_data["review_id"]
    assert review_id is not None

    q_resp = client.get("/api/v1/review-queue", params={"status": "pending"})
    assert q_resp.status_code == 200
    assert any(item["review_id"] == review_id for item in q_resp.json()["items"])

    patch_resp = client.patch(
        f"/api/v1/review-queue/{review_id}",
        json={
            "status": "overridden",
            "resolved_class": "floodwall_revetment",
            "reviewer_note": "Verified against DPWH BOQ: concrete revetment wall.",
        },
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "overridden"
    assert patch_resp.json()["resolved_class"] == "floodwall_revetment"

    # RFC 7807 error format check on missing review_id (404) and invalid body (422)
    not_found = client.patch(
        "/api/v1/review-queue/rev-does-not-exist",
        json={"status": "approved", "reviewer_note": "Testing 404"},
    )
    assert not_found.status_code == 404
    assert not_found.headers["content-type"].startswith("application/problem+json")
    assert not_found.json()["status"] == 404

    invalid = client.post("/api/v1/triage", json={"project_description": "x"})
    assert invalid.status_code == 422
    assert invalid.headers["content-type"].startswith("application/problem+json")

    # OpenAPI schema export check
    openapi_out = tmp_path / "openapi.json"
    export_openapi_schema(openapi_out, db_path=db_path)
    assert openapi_out.is_file()
