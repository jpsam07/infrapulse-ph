# Phase 12 Hybrid Semantic Search, pgvector OLTP, and Delta feature store

> Sources: InfraPulse PH Phase 12 verification run, 2026-12-31
> Raw: [Phase 12 applied AI, Hybrid Semantic Search, and PostgreSQL + pgvector verification receipt](../../raw/applied-ai/2026-12-31-phase12-applied-ai-search-and-pgvector.md), [Phase 12 FOSS dependency receipt](../../raw/architecture/phase12-foss-deps-receipt.json)
> Updated: 2026-12-31

## Overview

Phase 12 delivers `CAP-15` (`ADR-0011`), replacing single-process DuckDB locking for human-in-the-loop (HITL) review writes with transactional SQLAlchemy 2.0 and Alembic stores, adding Hybrid Semantic Search (BM25 + dense embeddings + Reciprocal Rank Fusion) gated by offline information-retrieval (IR) benchmarks, pinning ML feature snapshots to exact Delta Lake versions with MLflow OSS logging, and surfacing search and governance receipts in the `$0` static web app.

## Transactional OLTP and vector stores

- **Alembic migrations:** `alembic/versions/0001_initial_review_and_embeddings.py` manages `human_review_queue`, append-only `review_audit_log`, and `project_embeddings` across both dialects. Tier 1 runs zero-daemon against WAL SQLite (`sqlalchemy==2.1.10`, `alembic==1.20.1`); Tier 2 (`--profile lakehouse`) runs against PostgreSQL 17 with `pgvector` `VECTOR(128)` and an HNSW cosine index (`psycopg`, `pgvector` in optional group `postgres`).
- **Repository protocols:** `src/infrapulse/stores/` defines `ReviewStore` and `SearchStore`, selecting `PostgresReviewStore` / `PostgresSearchStore` when `INFRAPULSE_POSTGRES_DSN` is set and `EmbeddedReviewStore` / `EmbeddedSearchStore` otherwise. Every enqueue and resolution records an immutable event in `review_audit_log` (queryable at `GET /api/v1/review-queue/{review_id}/audit`).

## Hybrid Semantic Search and offline IR evaluation gate

- **Retrieval engine:** `src/infrapulse/search.py` fuses Okapi BM25 lexical rankings (with an exact `ContractID` boost) and dense cosine rankings via Reciprocal Rank Fusion (`k = 60`). Tier 1 uses a zero-network 128-dim `blake2b` hashed feature projector with domain concept clusters; Tier 2 optionally enables `sentence-transformers` behind the same `EmbeddingProvider` protocol.
- **IR benchmark:** `eval/search_queries.jsonl` contains 15 real DPWH flood-control queries (exact contract IDs, barangay/river locations, plain-English domain concepts, and typo-resilience cases) evaluated against the 150-project real corpus. Committed baseline `eval/search_baseline.json` verifies `Recall@5 = 1.0`, `MRR = 1.0`, and `NDCG@5 = 1.0` via `infrapulse eval-search` and offline pytest. **Superseded:** on the full `9,698`-contract corpus hybrid scores `0.7667` and BM25 `1.00`, so BM25 is now the default ([current results](production-ml-nlp-and-search.md)).

## Delta-pinned feature snapshots, API, and static web app

- **Feature lineage and MLflow OSS:** `src/infrapulse/features.py` (`infrapulse export-features`) exports versioned Parquet snapshots pinned to an exact `delta_table_version` with SHA-256 digests and logs run metadata to `MLflow OSS` HTTP REST in Tier 2 with deterministic local JSONL receipts in Tier 1.
- **API and static web app:** `src/infrapulse/api.py` (`docs/openapi.json`) exposes `GET /api/v1/search/hybrid` with structured problem-detail errors, OpenTelemetry spans, and Prometheus `/metrics`. `src/infrapulse/export.py` writes `search_eval.json`, powering client-side Hybrid Semantic Search (`web/src/utils/search.ts`), IR eval badges (`AiTriageView.tsx`), and governance receipts (`DataQualityView.tsx`) with zero backend dependency (`42 passed, 2 deselected` in pytest; `46/46` dbt; `npm run build` green in `1.82s`).

## See also

- [AI triage evaluation and FastAPI](triage-eval-and-api.md)
- [Phase 11 orchestration, governance, IaC, and PySpark parity](../architecture/phase-11-orchestration-governance-and-spark.md)
