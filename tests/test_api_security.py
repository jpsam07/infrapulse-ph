"""API key, error-leak, and metric-label checks for the FastAPI service (ADR-0018)."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from infrapulse import triage
from infrapulse.api import create_app

PROJECT = {"project_description": "Construction of revetment wall", "has_psgc_region_mismatch": True}
QUEUED = {**PROJECT, "enqueue_if_needed": True}
PROTECTED = [
    ("GET", "/api/v1/dq/quarantine", None),
    ("GET", "/api/v1/review-queue", None),
    ("GET", "/api/v1/review-queue/rev-1/audit", None),
    ("PATCH", "/api/v1/review-queue/rev-1", {"status": "approved"}),
    ("POST", "/api/v1/review-queue/sync-feedback", None),
    ("GET", "/api/v1/ml/delay-risk?live=true", None),
    ("POST", "/api/v1/triage", QUEUED),
    ("POST", "/api/v1/triage?provider=gemini", PROJECT),
]


@pytest.mark.parametrize(("method", "path", "body"), PROTECTED)
def test_protected_routes_need_the_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, method: str, path: str, body: dict | None
) -> None:
    monkeypatch.setenv("INFRAPULSE_API_KEY", "test-key")
    client = TestClient(create_app(db_path=tmp_path / "missing.duckdb"))
    assert client.request(method, path, json=body).status_code == 401
    assert client.request(method, path, json=body, headers={"X-API-Key": "wrong"}).status_code == 401

    # A deployment that requires a key but has none configured must refuse, not open up
    monkeypatch.delenv("INFRAPULSE_API_KEY")
    monkeypatch.setenv("INFRAPULSE_REQUIRE_API_KEY", "1")
    closed = TestClient(create_app(db_path=tmp_path / "missing.duckdb"))
    resp = closed.request(method, path, json=body)
    assert resp.status_code == 503
    assert "INFRAPULSE_API_KEY" in resp.json()["detail"]


def test_valid_key_allows_writes_and_open_routes_need_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("INFRAPULSE_API_KEY", "test-key")
    client = TestClient(create_app(db_path=tmp_path / "missing.duckdb"))
    assert client.get("/health").status_code == 200
    assert client.post("/api/v1/triage", json=PROJECT).status_code == 200
    queued = client.post("/api/v1/triage", json=QUEUED, headers={"X-API-Key": "test-key"})
    assert queued.status_code == 200
    assert queued.json()["review_id"]


def test_llm_failure_does_not_leak_the_provider_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[httpx.Request] = []

    def refuse(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(403)

    real_client = httpx.Client
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.setattr(
        triage.httpx, "Client", lambda **kw: real_client(transport=httpx.MockTransport(refuse), **kw)
    )
    client = TestClient(create_app(db_path=tmp_path / "missing.duckdb"), raise_server_exceptions=False)
    resp = client.post("/api/v1/triage?provider=gemini", json=PROJECT)
    assert resp.status_code == 502
    assert "gemini-secret" not in resp.text
    assert "gemini-secret" not in str(seen[0].url)
    assert seen[0].headers["x-goog-api-key"] == "gemini-secret"


def test_unknown_provider_is_a_client_error(tmp_path: Path) -> None:
    client = TestClient(create_app(db_path=tmp_path / "missing.duckdb"))
    assert client.post("/api/v1/triage?provider=nope", json=PROJECT).status_code == 422


def test_server_errors_hide_details_and_are_counted_by_route(tmp_path: Path) -> None:
    corrupt = tmp_path / "corrupt.duckdb"
    corrupt.write_text("not a database" * 1000)
    client = TestClient(create_app(db_path=corrupt), raise_server_exceptions=False)
    resp = client.get("/api/v1/projects")
    assert resp.status_code == 500
    assert resp.json()["detail"] == "Unexpected server error."
    assert "corrupt" not in resp.text

    client.get("/api/v1/review-queue/rev-abc123/audit")
    client.get("/wp-login.php")
    metrics = client.get("/metrics").text
    assert 'path="/api/v1/projects",status="500"' in metrics
    assert 'path="/api/v1/review-queue/{review_id}/audit"' in metrics
    assert 'path="unmatched",status="404"' in metrics
    assert "rev-abc123" not in metrics and "wp-login" not in metrics


def test_committed_openapi_schema_matches_the_api(tmp_path: Path) -> None:
    import json

    committed = json.loads(Path("docs/openapi.json").read_text(encoding="utf-8"))
    assert committed == json.loads(json.dumps(create_app(db_path=tmp_path / "x.duckdb").openapi())), (
        "Run: uv run infrapulse export-openapi"
    )
