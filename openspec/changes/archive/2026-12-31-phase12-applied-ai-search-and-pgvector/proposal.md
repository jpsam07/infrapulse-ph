## Why

Phase 11 delivered Dagster orchestration, medallion ETL templates, PySpark parity, runtime OpenLineage, OPA policies, OpenTofu HCL, FastAPI telemetry, composable Docker Compose profiles, and chaos recovery tests. However, `src/infrapulse/api.py` still serializes human-in-the-loop (HITL) review writes behind a single-process DuckDB `_WRITE_LOCK`, free-text DPWH project descriptions lack Hybrid Semantic Search with offline information-retrieval (IR) regression gates, and ML feature snapshots are not pinned to Delta Lake versions or logged to MLflow OSS.

Phase 12 delivers `CAP-15` per [ADR-0011](../../../../docs/adr/0011-sqlalchemy-postgres-pgvector-oltp-and-hybrid-search.md) while keeping Tier 1 offline, zero-daemon, and under 15 seconds in CI, and preserving the `$0` static GitHub Pages deployment.

## What Changes

- Introduce `ReviewStore` and `SearchStore` repository protocols under `src/infrapulse/stores/` (`base.py`, `embedded.py`, `postgres.py`) backed by SQLAlchemy 2.0 and versioned Alembic migrations (`alembic/`) for `human_review_queue`, append-only `review_audit_log`, and `project_embeddings`.
- Wire `src/infrapulse/api.py` HITL review endpoints to `ReviewStore` (embedded SQLite in Tier 1, `PostgreSQL + pgvector` in Tier 2 via `INFRAPULSE_POSTGRES_DSN`) and add `GET /api/v1/search/hybrid`.
- Implement `src/infrapulse/search.py` providing Hybrid Semantic Search (BM25 lexical scoring + dense vector similarity + Reciprocal Rank Fusion) with a deterministic zero-network embedding projector in Tier 1 and optional `sentence-transformers` + `pgvector` HNSW in Tier 2.
- Curate a real-project IR benchmark (`eval/search_queries.jsonl`) and committed regression baseline (`eval/search_baseline.json`) enforcing `Recall@5`, `MRR`, and `NDCG@5` gates via `infrapulse eval-search` and offline pytest.
- Implement `src/infrapulse/features.py` exporting versioned feature and training Parquet snapshots pinned to exact Delta Lake snapshot versions and logging runs to `MLflow OSS` (Tier 2 HTTP/SDK) with deterministic offline JSONL receipts in Tier 1.
- Surface Hybrid Semantic Search, IR evaluation receipts, and Phase 11/12 governance/lineage receipts in the static React/ECharts web app (`web/src/` and exported Gold JSON snapshots) while maintaining WCAG 2.2 AA compliance.

## Capabilities

### New Capabilities
- `applied-ai-search-and-pgvector`: SQLAlchemy 2.0 + Alembic `ReviewStore` and `SearchStore` protocols (embedded SQLite in Tier 1, `PostgreSQL + pgvector` HNSW in Tier 2), Hybrid Semantic Search (BM25 + dense + RRF) with offline IR eval gates (`Recall@5`, `MRR`, `NDCG@5`), Delta-pinned feature/training snapshots with `MLflow OSS` logging, FastAPI `/api/v1/search/hybrid`, and static web UI integration (`CAP-15`).

### Modified Capabilities
<!-- No existing archived spec requirements are weakened or removed. -->

## Impact

- **Python modules:** New `src/infrapulse/stores/` (`__init__.py`, `base.py`, `embedded.py`, `postgres.py`), `src/infrapulse/search.py`, `src/infrapulse/features.py`, and `alembic/` migrations; updates to `src/infrapulse/api.py`, `src/infrapulse/cli.py`, `src/infrapulse/export.py`, and `docs/openapi.json`.
- **Evaluation and fixtures:** New real-project `eval/search_queries.jsonl` and `eval/search_baseline.json` (zero synthetic rows).
- **Web app:** Updated static Gold JSON exports and `web/src/` UI components showing Hybrid Semantic Search, IR benchmark metrics, and governance/lineage receipts.
- **Dependencies:** Adds OSI-approved FOSS `sqlalchemy` (MIT) and `alembic` (MIT) to core dependencies (exact versions verified before install), plus optional Tier 2 `[dependency-groups]` for `postgres` (`psycopg[binary]`, `pgvector`) and `ml` (`sentence-transformers`, `mlflow-skinny`) so Tier 1 `uv sync` stays lightweight and zero-GPU.
- **Tier boundary and non-goals:** Default Tier 1 `uv run pytest -v` runs 100% offline with zero Docker containers, zero Postgres daemon, and zero remote model weight downloads. Executive brief, Rosetta Stone/FinOps TCO, Loom walkthrough, Archify diagram regeneration, and `tech-resources` Obsidian sync ship in Phase 13 (`CAP-16`).
