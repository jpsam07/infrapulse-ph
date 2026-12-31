"""FastAPI /api/v1 service with RFC 7807 errors, SQLAlchemy OLTP stores, and Hybrid Search (ADR-0004, ADR-0011)."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import duckdb
from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel

from infrapulse import __version__
from infrapulse.ml_risk import DEFAULT_ML_BASELINE_PATH, train_and_evaluate_delay_risk
from infrapulse.search import (
    EmbeddingProvider,
    get_embedding_provider,
    load_documents_from_duckdb,
    rank_bm25,
)
from infrapulse.semantic import resolve_serving_relations, sync_human_review_feedback
from infrapulse.stats import compute_inferential_stats_report
from infrapulse.stores import (
    ReviewStore,
    SearchStore,
    build_review_store,
    build_search_store,
)
from infrapulse.triage import (
    ReviewQueueItem,
    ReviewResolutionRequest,
    TriageInput,
    TriageResult,
    triage_project,
)

DEFAULT_DB_PATH = Path("data/warehouse/infrapulse.duckdb")


class ProblemDetail(BaseModel):
    """RFC 7807 structured HTTP problem detail."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str
    instance: str


def _problem_response(
    *,
    request: Request,
    status: int,
    title: str,
    detail: str,
    problem_type: str = "about:blank",
) -> JSONResponse:
    payload = ProblemDetail(
        type=problem_type,
        title=title,
        status=status,
        detail=detail,
        instance=str(request.url.path),
    )
    return JSONResponse(
        status_code=status,
        content=payload.model_dump(),
        media_type="application/problem+json",
    )


def _connect_read(db_path: Path) -> duckdb.DuckDBPyConnection:
    if not db_path.is_file():
        raise HTTPException(
            status_code=503,
            detail=f"DuckDB warehouse not found at {db_path}. Run `infrapulse build` first.",
        )
    return duckdb.connect(str(db_path), read_only=True)


def create_app(
    db_path: Path | None = None,
    tracer_provider: TracerProvider | None = None,
    review_store: ReviewStore | None = None,
    search_store: SearchStore | None = None,
    embedding_provider: EmbeddingProvider | None = None,
) -> FastAPI:
    """Create a configured FastAPI application bound to a DuckDB warehouse and OLTP stores."""
    resolved_db = db_path or Path(os.getenv("INFRAPULSE_DB_PATH", str(DEFAULT_DB_PATH)))
    active_review_store = review_store or build_review_store(resolved_db)
    active_search_store = search_store or build_search_store(resolved_db)
    active_embedder = embedding_provider or get_embedding_provider()
    registry = CollectorRegistry()
    http_requests_total = Counter(
        "infrapulse_http_requests_total",
        "Total HTTP requests handled by InfraPulse PH API",
        ["method", "path", "status"],
        registry=registry,
    )
    http_request_duration = Histogram(
        "infrapulse_http_request_duration_seconds",
        "HTTP request latency in seconds",
        ["method", "path"],
        registry=registry,
    )
    dq_quarantine_gauge = Gauge(
        "infrapulse_dq_quarantine_rows",
        "Current quarantined row count in DuckDB warehouse",
        registry=registry,
    )
    review_queue_pending_gauge = Gauge(
        "infrapulse_review_queue_pending",
        "Current pending human-in-the-loop review items",
        registry=registry,
    )
    tracer = (
        tracer_provider.get_tracer("infrapulse.api")
        if tracer_provider is not None
        else trace.get_tracer("infrapulse.api")
    )

    app = FastAPI(
        title="InfraPulse PH API",
        version=__version__,
        description=(
            "Philippine public flood-control infrastructure warehouse, data-quality audit, "
            "evaluated AI work-type triage, transactional human-in-the-loop review, "
            "Hybrid Semantic Search (BM25 + dense + RRF), and observability API."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def telemetry_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        started = time.perf_counter()
        route_path = request.url.path
        with tracer.start_as_current_span(f"{request.method} {route_path}") as span:
            span.set_attribute("http.method", request.method)
            span.set_attribute("http.route", route_path)
            response = await call_next(request)
            elapsed = time.perf_counter() - started
            span.set_attribute("http.status_code", response.status_code)
            http_requests_total.labels(
                method=request.method,
                path=route_path,
                status=str(response.status_code),
            ).inc()
            http_request_duration.labels(method=request.method, path=route_path).observe(elapsed)
            return response

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        return _problem_response(
            request=request,
            status=exc.status_code,
            title="HTTP Error",
            detail=str(exc.detail),
            problem_type=f"https://infrapulse.ph/errors/http-{exc.status_code}",
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return _problem_response(
            request=request,
            status=422,
            title="Validation Error",
            detail=json.dumps(exc.errors(), default=str),
            problem_type="https://infrapulse.ph/errors/validation-error",
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        return _problem_response(
            request=request,
            status=500,
            title="Internal Server Error",
            detail=str(exc),
            problem_type="https://infrapulse.ph/errors/internal-error",
        )

    @app.get("/health", tags=["Health"])
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "infrapulse-ph"}

    @app.get("/metrics", tags=["Observability"], include_in_schema=False)
    def metrics() -> Response:
        if resolved_db.is_file():
            try:
                con = duckdb.connect(str(resolved_db), read_only=True)
                try:
                    q_row = con.execute("SELECT COUNT(*) FROM quarantine_projects").fetchone()
                    if q_row:
                        dq_quarantine_gauge.set(float(q_row[0]))
                finally:
                    con.close()
            except Exception:
                pass
        try:
            review_queue_pending_gauge.set(float(active_review_store.pending_count()))
        except Exception:
            pass
        return Response(content=generate_latest(registry), media_type=CONTENT_TYPE_LATEST)

    @app.get("/ready", tags=["Health"])
    def ready() -> dict[str, Any]:
        con = _connect_read(resolved_db)
        try:
            relations = resolve_serving_relations(con)
            row = con.execute(f"SELECT COUNT(*) FROM {relations['regional_summary']}").fetchone()
            regions = int(row[0]) if row else 0
            return {
                "status": "ready",
                "db_path": str(resolved_db),
                "semantic_source": relations["semantic_source"],
                "regions": regions,
            }
        finally:
            con.close()

    @app.get("/api/v1/kpis/regional", tags=["KPIs"])
    def get_regional_kpis() -> dict[str, Any]:
        cols = [
            "region_key",
            "project_count",
            "total_contract_cost_php",
            "avg_contract_cost_php",
            "avg_budget_variance_pct",
            "avg_schedule_variance_days",
            "psgc_mismatch_count",
            "psgc_mismatch_pct",
            "missing_municipality_count",
            "national_spend_share_pct",
            "spend_rank",
        ]
        con = _connect_read(resolved_db)
        try:
            relations = resolve_serving_relations(con)
            rows = con.execute(
                f"SELECT {', '.join(cols)} FROM {relations['regional_summary']}"
            ).fetchall()
            items = [dict(zip(cols, r, strict=True)) for r in rows]
            return {
                "semantic_source": relations["semantic_source"],
                "count": len(items),
                "items": items,
            }
        finally:
            con.close()

    @app.get("/api/v1/kpis/contractors", tags=["KPIs"])
    def get_contractor_kpis(
        limit: int = Query(default=25, ge=1, le=200),
    ) -> dict[str, Any]:
        cols = [
            "contractor_clean",
            "is_joint_venture",
            "project_count",
            "total_contract_cost_php",
            "spend_share_pct",
            "cumulative_spend_pct",
            "national_hhi",
        ]
        con = _connect_read(resolved_db)
        try:
            relations = resolve_serving_relations(con)
            rows = con.execute(
                f"SELECT {', '.join(cols)} FROM {relations['contractor_concentration']} LIMIT ?",
                [limit],
            ).fetchall()
            items = [dict(zip(cols, r, strict=True)) for r in rows]
            national_hhi = float(items[0]["national_hhi"]) if items else 0.0
            return {
                "semantic_source": relations["semantic_source"],
                "count": len(items),
                "national_hhi": national_hhi,
                "items": items,
            }
        finally:
            con.close()

    @app.get("/api/v1/kpis/rainfall-vs-spend", tags=["KPIs"])
    def get_rainfall_vs_spend() -> dict[str, Any]:
        cols = [
            "region_key",
            "infra_year",
            "project_count",
            "total_contract_cost_php",
            "annual_precipitation_mm",
            "heavy_rain_days",
        ]
        con = _connect_read(resolved_db)
        try:
            relations = resolve_serving_relations(con)
            rows = con.execute(
                f"SELECT {', '.join(cols)} FROM {relations['rainfall_vs_spend']}"
            ).fetchall()
            items = [dict(zip(cols, r, strict=True)) for r in rows]
            return {
                "semantic_source": relations["semantic_source"],
                "count": len(items),
                "items": items,
            }
        finally:
            con.close()

    @app.get("/api/v1/projects", tags=["Projects"])
    def list_projects(
        limit: int = Query(default=25, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
        region_key: str | None = None,
        infra_year: int | None = None,
        has_psgc_mismatch: bool | None = None,
        cost_exceeds_abc: bool | None = None,
        q: str | None = None,
    ) -> dict[str, Any]:
        where: list[str] = []
        params: list[Any] = []
        if region_key:
            where.append("region_key = ?")
            params.append(region_key)
        if infra_year is not None:
            where.append("infra_year = ?")
            params.append(infra_year)
        if has_psgc_mismatch is not None:
            where.append("has_psgc_region_mismatch = ?")
            params.append(has_psgc_mismatch)
        if cost_exceeds_abc is True:
            where.append("contract_cost_php > abc_php")
        elif cost_exceeds_abc is False:
            where.append("contract_cost_php <= abc_php")
        if q:
            where.append(
                "(LOWER(project_description) LIKE ? OR LOWER(contract_id) LIKE ? OR LOWER(contractor_clean) LIKE ?)"
            )
            like = f"%{q.strip().lower()}%"
            params.extend([like, like, like])

        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        con = _connect_read(resolved_db)
        try:
            relations = resolve_serving_relations(con)
            proj_rel = relations["projects_serving"]
            using_dbt_obt = relations["semantic_source"] == "dbt_gold_marts"
            cols = [
                "global_id",
                "contract_id",
                "infra_year",
                "region_key",
                "province_reported",
                "psgc_expected_region_key",
                "municipality_clean",
                "project_description",
                "type_of_work",
                "contractor_clean",
                "abc_php",
                "contract_cost_php",
                "budget_variance_pct",
                "has_psgc_region_mismatch",
                "has_missing_municipality",
            ]
            if using_dbt_obt:
                cols.extend(["verified_work_type", "effective_work_type", "has_human_override"])
            total_row = con.execute(
                f"SELECT COUNT(*) FROM {proj_rel} {where_sql}", params
            ).fetchone()
            total = int(total_row[0]) if total_row else 0
            rows = con.execute(
                f"SELECT {', '.join(cols)} FROM {proj_rel} {where_sql} "
                "ORDER BY contract_cost_php DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            items = [dict(zip(cols, r, strict=True)) for r in rows]
            return {
                "semantic_source": relations["semantic_source"],
                "total": total,
                "limit": limit,
                "offset": offset,
                "items": items,
            }
        finally:
            con.close()

    @app.get("/api/v1/dq/runs", tags=["Data Quality"])
    def get_dq_runs(limit: int = Query(default=20, ge=1, le=100)) -> dict[str, Any]:
        cols = [
            "batch_id",
            "evaluated_at",
            "bronze_rows",
            "silver_rows",
            "quarantined_rows",
            "quarantine_rate_pct",
            "psgc_mismatch_count",
            "psgc_mismatch_pct",
            "missing_municipality_count",
            "cost_exceeds_abc_count",
            "cost_exceeds_abc_pct",
            "sla_status",
            "sla_messages_json",
        ]
        con = _connect_read(resolved_db)
        try:
            rows = con.execute(
                f"SELECT {', '.join(cols)} FROM meta_dq_runs ORDER BY evaluated_at DESC LIMIT ?",
                [limit],
            ).fetchall()
            items = [
                {
                    col: (val.isoformat() if hasattr(val, "isoformat") else val)
                    for col, val in zip(cols, r, strict=True)
                }
                for r in rows
            ]
            return {"count": len(items), "items": items}
        finally:
            con.close()

    @app.get("/api/v1/dq/quarantine", tags=["Data Quality"])
    def get_quarantine(
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
    ) -> dict[str, Any]:
        cols = ["batch_id", "quarantined_at", "global_id", "contract_id", "rule_name", "reason"]
        con = _connect_read(resolved_db)
        try:
            total_row = con.execute("SELECT COUNT(*) FROM quarantine_projects").fetchone()
            total = int(total_row[0]) if total_row else 0
            rows = con.execute(
                f"SELECT {', '.join(cols)} FROM quarantine_projects ORDER BY quarantined_at DESC LIMIT ? OFFSET ?",
                [limit, offset],
            ).fetchall()
            items = [
                {
                    col: (val.isoformat() if hasattr(val, "isoformat") else val)
                    for col, val in zip(cols, r, strict=True)
                }
                for r in rows
            ]
            return {"total": total, "limit": limit, "offset": offset, "items": items}
        finally:
            con.close()

    def ensure_search_index() -> None:
        if active_search_store.count_documents() > 0:
            return
        if not resolved_db.is_file():
            raise HTTPException(
                status_code=503,
                detail=f"DuckDB warehouse not found at {resolved_db}. Run `infrapulse build` first.",
            )
        docs = load_documents_from_duckdb(resolved_db)
        if docs:
            embeddings = active_embedder.embed_batch([d.searchable_text() for d in docs])
            active_search_store.upsert_documents(docs, embeddings, provider=active_embedder.provider_name)

    @app.get("/api/v1/search", tags=["Search"])
    def search_bm25(
        q: str = Query(..., min_length=1, description="Contract ID, location, or flood-control search query"),
        region_key: str | None = Query(default=None),
        limit: int = Query(default=10, ge=1, le=50),
    ) -> dict[str, Any]:
        """Default search. BM25 beats hybrid on the committed 15-query evaluation set."""
        ensure_search_index()
        docs = [doc for doc, _ in active_search_store.load_documents(region_key=region_key)]
        hits = rank_bm25(q, docs, limit=limit)
        return {"query": q, "mode": "bm25", "count": len(hits), "items": [h.model_dump() for h in hits]}

    @app.get("/api/v1/search/hybrid", tags=["Hybrid Search"])
    def search_hybrid(
        q: str = Query(..., min_length=1, description="Contract ID, location, or flood-control search query"),
        region_key: str | None = Query(default=None),
        limit: int = Query(default=10, ge=1, le=50),
        rrf_k: int = Query(default=60, ge=1, le=200),
    ) -> dict[str, Any]:
        """Experimental: BM25 plus dense vectors fused with RRF. Scores below BM25 alone so far."""
        ensure_search_index()
        query_embedding = active_embedder.embed(q)
        hits = active_search_store.hybrid_search(
            q,
            query_embedding,
            region_key=region_key,
            limit=limit,
            rrf_k=rrf_k,
        )
        return {
            "query": q,
            "provider": active_embedder.provider_name,
            "rrf_k": rrf_k,
            "count": len(hits),
            "items": [h.model_dump() for h in hits],
        }

    @app.post("/api/v1/triage", response_model=TriageResult, tags=["AI Triage"])
    def post_triage(
        payload: TriageInput,
        provider: str | None = Query(
            default=None,
            description="Optional classifier tier: heuristic_rules, supervised_nlp, or LLM adapter",
        ),
    ) -> TriageResult:
        result = triage_project(payload, provider=provider)
        if payload.enqueue_if_needed and result.needs_human_review:
            review_id = active_review_store.enqueue(payload, result)
            result = result.model_copy(update={"review_id": review_id})
        return result

    @app.get("/api/v1/ml/delay-risk", tags=["Classical ML"])
    def get_ml_delay_risk(live: bool = Query(default=False)) -> dict[str, Any]:
        if not live and DEFAULT_ML_BASELINE_PATH.is_file():
            return dict(json.loads(DEFAULT_ML_BASELINE_PATH.read_text(encoding="utf-8")))
        if not resolved_db.is_file():
            raise HTTPException(
                status_code=503,
                detail=f"DuckDB warehouse not found at {resolved_db}. Run `infrapulse build` first.",
            )
        return train_and_evaluate_delay_risk(db_path=resolved_db).model_dump()

    @app.get("/api/v1/ml/stats", tags=["Inferential Statistics"])
    def get_inferential_stats() -> dict[str, Any]:
        if not resolved_db.is_file():
            raise HTTPException(
                status_code=503,
                detail=f"DuckDB warehouse not found at {resolved_db}. Run `infrapulse build` first.",
            )
        return compute_inferential_stats_report(
            resolved_db,
            n_bootstrap=400,
            n_permutations=200,
        ).model_dump()

    @app.get("/api/v1/review-queue", tags=["Human Review"])
    def get_review_queue(
        status: str | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
    ) -> dict[str, Any]:
        items = active_review_store.list_items(status=status, limit=limit, offset=offset)
        return {"count": len(items), "items": [i.model_dump() for i in items]}

    @app.get("/api/v1/review-queue/{review_id}/audit", tags=["Human Review"])
    def get_review_audit(review_id: str) -> dict[str, Any]:
        events = active_review_store.list_audit_events(review_id=review_id)
        return {"review_id": review_id, "count": len(events), "events": [e.model_dump() for e in events]}

    @app.patch("/api/v1/review-queue/{review_id}", response_model=ReviewQueueItem, tags=["Human Review"])
    def patch_review_queue(
        review_id: str,
        resolution: ReviewResolutionRequest,
    ) -> ReviewQueueItem:
        updated = active_review_store.resolve(review_id, resolution)
        if not updated:
            raise HTTPException(
                status_code=404,
                detail=f"Review queue item '{review_id}' was not found.",
            )
        return updated

    @app.post("/api/v1/review-queue/sync-feedback", tags=["Human Review"])
    def post_sync_feedback() -> dict[str, Any]:
        if not resolved_db.is_file():
            raise HTTPException(
                status_code=503,
                detail=f"DuckDB warehouse not found at {resolved_db}. Run `infrapulse build` first.",
            )
        return sync_human_review_feedback(resolved_db, review_store=active_review_store)

    return app


def export_openapi_schema(out_path: Path, db_path: Path | None = None) -> Path:
    """Write the FastAPI OpenAPI 3.1 JSON schema to disk without starting a server."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    schema = create_app(db_path=db_path).openapi()
    out_path.write_text(json.dumps(schema, indent=2), encoding="utf-8")
    return out_path


app = create_app()
