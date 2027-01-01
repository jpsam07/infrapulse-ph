"""Offline Phase 12 tests: Alembic, SQLAlchemy stores, Hybrid Search IR eval, Delta features, and API."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.pool import NullPool

from infrapulse.api import create_app
from infrapulse.features import export_feature_snapshot
from infrapulse.lakehouse import export_lakehouse_delta_and_iceberg
from infrapulse.search import (
    DEFAULT_SEARCH_BASELINE_PATH,
    DEFAULT_SEARCH_QUERIES_PATH,
    check_search_regression,
    fuse_hybrid_rankings,
    get_embedding_provider,
    load_documents_from_jsonl,
    run_search_evaluation,
)
from infrapulse.stores import (
    Base,
    EmbeddedReviewStore,
    EmbeddedSearchStore,
    PostgresReviewStore,
    PostgresSearchStore,
    build_review_store,
    build_search_store,
)
from infrapulse.triage import ReviewResolutionRequest, TriageInput, triage_project
from infrapulse.warehouse import build_warehouse
from tests.test_milestone1 import _write_real_sample_fixture


def test_alembic_upgrade_downgrade_and_reupgrade_sqlite(tmp_path: Path) -> None:
    sqlite_file = tmp_path / "alembic_test.sqlite3"
    url = f"sqlite:///{sqlite_file.resolve()}"
    env = dict(os.environ)
    env["INFRAPULSE_ALEMBIC_URL"] = url

    up = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert up.returncode == 0, up.stderr

    # The migrations and the models must describe the same tables
    engine = create_engine(url)
    with engine.connect() as conn:
        assert compare_metadata(MigrationContext.configure(conn), Base.metadata) == []
    engine.dispose()

    engine = create_engine(url, future=True, poolclass=NullPool)
    tables = set(inspect(engine).get_table_names())
    assert {"human_review_queue", "review_audit_log", "project_embeddings"}.issubset(tables)

    down = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "base"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert down.returncode == 0, down.stderr
    tables_after_down = set(inspect(engine).get_table_names())
    assert "human_review_queue" not in tables_after_down
    assert "review_audit_log" not in tables_after_down
    assert "project_embeddings" not in tables_after_down

    reup = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert reup.returncode == 0, reup.stderr
    assert {"human_review_queue", "review_audit_log", "project_embeddings"}.issubset(
        set(inspect(engine).get_table_names())
    )


def test_review_store_concurrency_audit_log_and_factory(tmp_path: Path) -> None:
    db_path = tmp_path / "warehouse.duckdb"
    store = build_review_store(db_path, postgres_dsn="")
    search_store = build_search_store(db_path, postgres_dsn="")
    assert isinstance(store, EmbeddedReviewStore)
    assert isinstance(search_store, EmbeddedSearchStore)

    pg_store = build_review_store(db_path, postgres_dsn="postgresql+psycopg://u:p@localhost:5432/db")
    pg_search = build_search_store(db_path, postgres_dsn="postgresql+psycopg://u:p@localhost:5432/db")
    assert isinstance(pg_store, PostgresReviewStore)
    assert isinstance(pg_search, PostgresSearchStore)

    def _enqueue_worker(idx: int) -> str:
        inp = TriageInput(
            global_id=f"GID-{idx}",
            contract_id=f"24TEST00{idx}",
            project_description="Construction of Flood Mitigation Structure along River",
            type_of_work="Construction of Flood Mitigation Structure",
            region_key="NCR",
            abc_php=50_000_000.0,
            contract_cost_php=55_000_000.0,
            has_psgc_region_mismatch=True,
        )
        res = triage_project(inp)
        return store.enqueue(inp, res)

    with ThreadPoolExecutor(max_workers=4) as pool:
        review_ids = list(pool.map(_enqueue_worker, range(8)))

    assert len(set(review_ids)) == 8
    assert store.pending_count() == 8

    target_id = review_ids[0]
    resolved = store.resolve(
        target_id,
        ReviewResolutionRequest(
            status="overridden",
            resolved_class="floodwall_revetment",
            reviewer_note="Verified from DPWH POW",
        ),
    )
    assert resolved is not None
    assert resolved.status == "overridden"
    assert resolved.resolved_class == "floodwall_revetment"
    assert store.pending_count() == 7

    audit_events = store.list_audit_events(review_id=target_id)
    assert [e.event_type for e in audit_events] == ["enqueued", "resolved"]
    assert audit_events[1].payload["resolved_class"] == "floodwall_revetment"


def test_hybrid_search_exact_contract_id_and_semantic_rrf() -> None:
    docs = load_documents_from_jsonl()
    embedder = get_embedding_provider("offline")
    embs = embedder.embed_batch([d.searchable_text() for d in docs])

    # Exact ContractID precision via BM25 + RRF
    exact_hits = fuse_hybrid_rankings("22PL0026", docs, embs, embedder.embed("22PL0026"), limit=5)
    assert exact_hits
    assert exact_hits[0].contract_id == "22PL0026"
    assert exact_hits[0].bm25_rank == 1
    assert exact_hits[0].rrf_score > 0.0

    # Conceptual flood-control phrasing
    sem_query = "riverbank slope stabilization Taguig Bagumbayan Napindan"
    sem_hits = fuse_hybrid_rankings(sem_query, docs, embs, embedder.embed(sem_query), limit=5)
    top5_ids = {h.contract_id for h in sem_hits}
    assert {"22OB0130", "23OB0448"}.issubset(top5_ids)
    assert sem_hits[0].dense_rank is not None


def test_offline_ir_search_eval_meets_committed_baseline(tmp_path: Path) -> None:
    report = run_search_evaluation(
        queries_path=DEFAULT_SEARCH_QUERIES_PATH,
        provider="offline",
    )
    assert report["query_count"] == 15
    assert report["recall_at_5"] >= 0.90
    assert report["mrr"] >= 0.90
    assert report["ndcg_at_5"] >= 0.90

    check = check_search_regression(report, baseline_path=DEFAULT_SEARCH_BASELINE_PATH)
    assert check["passed"] is True

    # Verify regression gate catches drops beyond tolerance
    bad_report = dict(report)
    bad_report["mrr"] = 0.50
    bad_check = check_search_regression(bad_report, baseline_path=DEFAULT_SEARCH_BASELINE_PATH)
    assert bad_check["passed"] is False
    assert bad_check["metrics"]["mrr"]["passed"] is False


def test_delta_pinned_feature_snapshot_and_offline_mlflow_receipt(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    _write_real_sample_fixture(raw_dir)
    db_path = tmp_path / "warehouse.duckdb"
    lakehouse_dir = tmp_path / "lakehouse"
    features_dir = tmp_path / "features"

    build_warehouse(raw_dir, db_path, batch_id="phase12-feat-test")
    export_lakehouse_delta_and_iceberg(db_path, lakehouse_dir, export_iceberg=False)

    delta_gold_fact = lakehouse_dir / "gold" / "fact_flood_projects"
    receipt = export_feature_snapshot(
        delta_gold_fact,
        features_dir,
        tracking_uri="",
    )
    assert receipt.delta_table_version == 0
    assert receipt.row_count > 0
    assert Path(receipt.snapshot_parquet_path).is_file()
    assert Path(receipt.manifest_path).is_file()
    assert receipt.mlflow_mode == "offline_jsonl"

    # Verify delta_table_version column is pinned inside exported Parquet rows
    con = duckdb.connect()
    try:
        vers = con.execute(
            "SELECT DISTINCT delta_table_version FROM read_parquet(?)",
            [receipt.snapshot_parquet_path],
        ).fetchall()
        assert vers == [(0,)]
    finally:
        con.close()

    # Verify offline MLflow JSONL receipt
    lines = [
        json.loads(line)
        for line in Path(receipt.mlflow_receipt_path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(lines) == 1
    assert lines[0]["params"]["delta_table_version"] == "0"
    assert lines[0]["params"]["parquet_sha256"] == receipt.sha256
    assert lines[0]["metrics"]["row_count"] == float(receipt.row_count)


def test_fastapi_hybrid_search_and_review_audit_endpoints(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    _write_real_sample_fixture(raw_dir)
    db_path = tmp_path / "api_phase12.duckdb"
    build_warehouse(raw_dir, db_path, batch_id="phase12-api-test")

    app = create_app(db_path=db_path)
    client = TestClient(app)

    # 1. Hybrid search endpoint
    resp = client.get("/api/v1/search/hybrid", params={"q": "flood control", "limit": 5})
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] >= 1
    assert body["rrf_k"] == 60
    assert "rrf_score" in body["items"][0]
    assert "bm25_rank" in body["items"][0]
    assert "dense_rank" in body["items"][0]

    default = client.get("/api/v1/search", params={"q": "flood control", "limit": 5}).json()
    assert default["mode"] == "bm25"
    assert default["items"][0]["bm25_rank"] == 1
    assert default["items"][0]["dense_rank"] is None

    # 2. Invalid empty query returns RFC 7807 ProblemDetail
    bad = client.get("/api/v1/search/hybrid", params={"q": ""})
    assert bad.status_code == 422
    assert bad.headers["content-type"].startswith("application/problem+json")

    # 3. ReviewStore enqueue -> resolve -> append-only audit log
    tri = client.post(
        "/api/v1/triage",
        json={
            "contract_id": "24P12AUDIT",
            "project_description": "Construction of Flood Mitigation Structure",
            "type_of_work": "Construction of Flood Mitigation Structure",
            "region_key": "Region III",
            "abc_php": 10_000_000.0,
            "contract_cost_php": 12_500_000.0,
            "has_psgc_region_mismatch": True,
            "enqueue_if_needed": True,
        },
    )
    assert tri.status_code == 200
    review_id = tri.json()["review_id"]
    assert review_id is not None

    patch = client.patch(
        f"/api/v1/review-queue/{review_id}",
        json={"status": "overridden", "resolved_class": "dike_levee", "reviewer_note": "Confirmed dike scope"},
    )
    assert patch.status_code == 200
    assert patch.json()["status"] == "overridden"

    audit = client.get(f"/api/v1/review-queue/{review_id}/audit")
    assert audit.status_code == 200
    events = audit.json()["events"]
    assert [e["event_type"] for e in events] == ["enqueued", "resolved"]

    # 4. Prometheus metrics endpoint still clean with ReviewStore gauge
    metrics_resp = client.get("/metrics")
    assert metrics_resp.status_code == 200
    assert "infrapulse_review_queue_pending" in metrics_resp.text


@pytest.mark.parametrize("bad_provider", ["nonexistent_embedder"])
def test_invalid_embedding_provider_raises(bad_provider: str) -> None:
    with pytest.raises(ValueError, match="Unsupported embedding provider"):
        get_embedding_provider(bad_provider)
