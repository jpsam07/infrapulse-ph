"""Offline Tier 1 tests for Phase 11 orchestration, governance, IaC, and telemetry (CAP-13, CAP-14)."""

from __future__ import annotations

import csv
import json
import logging
from decimal import Decimal
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from infrapulse.api import create_app
from infrapulse.features import log_mlflow_run
from infrapulse.openlineage_emitter import OpenLineageEmitter
from infrapulse.warehouse import build_warehouse
from orchestration.dagster import (
    ASSET_GRAPH_SPEC,
    INFRA_YEAR_PARTITIONS,
    defs,
    get_asset_lineage_edges,
    materialize_infra_year_partition,
)
from tests.raw_fixtures import write_psgc_and_weather

FIXTURE_PATH = Path("tests/fixtures/phase10_two_snapshot_real_rows.json")


def _stage_real_fixture_raw_dir(tmp_path: Path) -> Path:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    raw_dir = tmp_path / "raw"
    write_psgc_and_weather(raw_dir)
    rows = fixture["snapshot_1"]
    with (raw_dir / "bettergov_flood_control.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fixture["headers"])
        writer.writeheader()
        writer.writerows(rows)
    return raw_dir


def test_dagster_asset_graph_and_infra_year_partition_backfill(tmp_path: Path) -> None:
    asset_keys = {spec.key for spec in ASSET_GRAPH_SPEC}
    assert {
        "raw_bettergov_dlt",
        "duckdb_awap_warehouse",
        "dbt_medallion_models",
        "lakehouse_delta_iceberg",
        "bi_exports",
        "feature_snapshot",
        "infra_year_partition_slice",
    }.issubset(asset_keys)
    assert INFRA_YEAR_PARTITIONS == ("2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025")
    assert defs is not None

    edges = set(get_asset_lineage_edges())
    assert ("source_files", "raw_bettergov_dlt") in edges
    assert ("raw_bettergov_dlt", "duckdb_awap_warehouse") in edges
    assert ("duckdb_awap_warehouse", "dbt_medallion_models") in edges
    assert ("dbt_medallion_models", "lakehouse_delta_iceberg") in edges
    assert ("duckdb_awap_warehouse", "infra_year_partition_slice") in edges

    raw_dir = _stage_real_fixture_raw_dir(tmp_path)
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"
    build_warehouse(raw_dir, db_path, batch_id="dagster-backfill-test")

    receipt_2024 = materialize_infra_year_partition(db_path, "2024")
    assert receipt_2024["partition_key"] == "2024"
    assert receipt_2024["row_count"] >= 1
    assert Decimal(receipt_2024["total_cost_php"]) > Decimal("0.00")


def test_openlineage_runtime_events_include_schema_and_column_lineage(tmp_path: Path) -> None:
    raw_dir = _stage_real_fixture_raw_dir(tmp_path)
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"
    lineage_path = tmp_path / "lineage" / "events.jsonl"

    build_warehouse(raw_dir, db_path, batch_id="ol-test-1", openlineage_path=lineage_path)

    events = [json.loads(line) for line in lineage_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert [e["eventType"] for e in events] == ["START", "COMPLETE"]
    assert events[0]["run"]["runId"] == events[1]["run"]["runId"]
    assert events[1]["job"]["namespace"] == "infrapulse-ph"

    output_by_name = {ds["name"]: ds for ds in events[1]["outputs"]}
    assert "silver_flood_projects" in output_by_name
    assert "fact_flood_projects" in output_by_name
    assert "schema" in output_by_name["silver_flood_projects"]["facets"]
    assert "columnLineage" in output_by_name["silver_flood_projects"]["facets"]
    assert "abc_php" in output_by_name["silver_flood_projects"]["facets"]["columnLineage"]["fields"]


def test_unreachable_services_warn_without_credentials(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    url = "http://user:hunter2@127.0.0.1:9"  # Nothing listens here
    with caplog.at_level(logging.WARNING, logger="infrapulse"):
        OpenLineageEmitter(marquez_url=url).emit(event_type="START", job_name="j", run_id="r")
        record = log_mlflow_run(params={}, metrics={}, tracking_uri=url, receipt_path=tmp_path / "runs.jsonl")
    assert record["mode"] == "offline_jsonl"
    marquez, mlflow = (r.getMessage() for r in caplog.records)
    assert "Marquez" in marquez and "MLflow" in mlflow
    assert "hunter2" not in caplog.text


def test_fastapi_opentelemetry_spans_and_prometheus_metrics(tmp_path: Path) -> None:
    raw_dir = _stage_real_fixture_raw_dir(tmp_path)
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"
    build_warehouse(raw_dir, db_path, batch_id="api-otel-test")

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))

    app = create_app(db_path=db_path, tracer_provider=provider)
    client = TestClient(app)

    health_resp = client.get("/health")
    assert health_resp.status_code == 200

    metrics_resp = client.get("/metrics")
    assert metrics_resp.status_code == 200
    assert "infrapulse_http_requests_total" in metrics_resp.text
    assert "infrapulse_http_request_duration_seconds" in metrics_resp.text
    assert "infrapulse_dq_quarantine_rows" in metrics_resp.text

    spans = exporter.get_finished_spans()
    assert any(s.name == "GET /health" for s in spans)
    health_span = next(s for s in spans if s.name == "GET /health")
    assert health_span.attributes is not None
    assert health_span.attributes.get("http.status_code") == 200


def test_docker_compose_defines_composable_lakehouse_and_observability_profiles() -> None:
    compose = yaml.safe_load(Path("docker-compose.yml").read_text(encoding="utf-8"))
    services = compose["services"]

    lakehouse_services = {
        name for name, cfg in services.items() if "lakehouse" in cfg.get("profiles", [])
    }
    observability_services = {
        name for name, cfg in services.items() if "observability" in cfg.get("profiles", [])
    }

    assert {"postgres", "api", "dagster", "mlflow", "superset"}.issubset(
        lakehouse_services
    )
    assert {"marquez", "prometheus"}.issubset(observability_services)
    assert not {"unity-catalog", "seaweedfs", "opa"} & set(services)

    # Guardrail: zero MinIO AGPL images
    for name, cfg in services.items():
        image = str(cfg.get("image", "")).lower()
        assert "minio" not in image, f"Forbidden MinIO image on service {name}: {image}"
        assert "healthcheck" in cfg, f"Missing healthcheck on service {name}"
