# Phase 12 applied AI, Hybrid Semantic Search, and PostgreSQL + pgvector verification receipt

- **Captured:** `2026-12-31`
- **Capability:** `CAP-15` (`ADR-0011`)
- **Branch:** `feat/phase12-applied-ai-search-and-pgvector`

## Implemented components

1. **SQLAlchemy 2.0 + Alembic OLTP stores (`src/infrapulse/stores/`, `alembic/`):**
   - `alembic.ini`, `alembic/env.py`, and `alembic/versions/0001_initial_review_and_embeddings.py` create `human_review_queue`, append-only `review_audit_log`, and `project_embeddings` (dual-dialect WAL SQLite in Tier 1; PostgreSQL 17 + `pgvector` `VECTOR(128)` HNSW cosine index in Tier 2).
   - `ReviewStore` and `SearchStore` protocols in `src/infrapulse/stores/base.py`, implemented by `EmbeddedReviewStore` / `EmbeddedSearchStore` (`embedded.py`) and `PostgresReviewStore` / `PostgresSearchStore` (`postgres.py`), selected via `INFRAPULSE_POSTGRES_DSN` in `src/infrapulse/stores/__init__.py`.
2. **Hybrid Semantic Search and offline IR evaluation gate (`src/infrapulse/search.py`, `eval/`):**
   - Okapi BM25 lexical scoring (with exact `ContractID` boost) fused with 128-dim deterministic `blake2b` hashed dense vectors (and optional Tier 2 `sentence-transformers`) via Reciprocal Rank Fusion (`k = 60`).
   - Curated 15-query real-project IR benchmark (`eval/search_queries.jsonl`, zero synthetic rows) over the 150-project corpus (`eval/labeled_projects.jsonl`) and committed baseline (`eval/search_baseline.json`): `Recall@5 = 1.0`, `MRR = 1.0`, `NDCG@5 = 1.0`.
3. **Delta-pinned feature snapshots and MLflow OSS logging (`src/infrapulse/features.py`):**
   - `export_feature_snapshot()` exports versioned Parquet snapshots pinned to exact Delta Lake snapshot versions (`delta_table_version`, SHA-256 checksum, companion `.manifest.json`) and logs runs to `MLflow OSS` HTTP REST when `MLFLOW_TRACKING_URI` is set, with deterministic offline JSONL receipts (`offline_jsonl`) in Tier 1.
4. **FastAPI, CLI, and static web UI (`src/infrapulse/api.py`, `cli.py`, `export.py`, `web/src/`):**
   - Wired `/api/v1/triage`, `/api/v1/review-queue`, `/api/v1/review-queue/{review_id}`, and new `/api/v1/review-queue/{review_id}/audit` to `ReviewStore`; added `GET /api/v1/search/hybrid`; refreshed `docs/openapi.json` (`v0.6.0`).
   - Added CLI commands `infrapulse eval-search`, `infrapulse search`, and `infrapulse export-features`.
   - Exported `web/public/data/search_eval.json` and added client-side Hybrid Semantic Search (`web/src/utils/hybridSearch.ts`), IR eval badges (`AiTriageView.tsx`), and lakehouse governance receipts (`DataQualityView.tsx`).

## Observed verification outputs

- `uv run ruff check .`: `All checks passed!`
- `uv run mypy src`: `Success: no issues found in 25 source files`
- `uv run pytest -v`: `42 passed, 2 deselected` (offline Tier 1, zero Docker, zero JVM)
- `uv run dbt build --project-dir dbt --profiles-dir dbt`: `PASS=46 WARN=0 ERROR=0 SKIP=0 TOTAL=46` (`0.53s`)
- `cd web && npm run build`: `tsc -b && vite build` succeeded in `1.82s`
- `uv run infrapulse eval-search`: `recall_at_5 = 1.0`, `mrr = 1.0`, `ndcg_at_5 = 1.0`, `regression_check.passed = true`
