## 1. Dependencies and Alembic setup

- [x] 1.1 Verify OSI-approved FOSS versions and licenses for `sqlalchemy` and `alembic` (core) plus optional Tier 2 groups (`psycopg`, `pgvector`, `sentence-transformers`, `mlflow-skinny`), record a raw receipt under `.knowledge/raw/architecture/`, and update `pyproject.toml` and `uv.lock`.
- [x] 1.2 Initialize `alembic.ini`, `alembic/env.py`, and initial migration `alembic/versions/0001_initial_review_and_embeddings.py` creating `human_review_queue`, `review_audit_log`, and `project_embeddings` (dual-dialect SQLite + PostgreSQL/`pgvector` HNSW).

## 2. Repository protocols and OLTP stores (CAP-15)

- [x] 2.1 Implement `src/infrapulse/stores/base.py` defining SQLAlchemy 2.0 ORM models (`HumanReviewQueueRow`, `ReviewAuditLogRow`, `ProjectEmbeddingRow`) and `ReviewStore` / `SearchStore` protocols.
- [x] 2.2 Implement `src/infrapulse/stores/embedded.py` (WAL SQLite Tier 1 store), `src/infrapulse/stores/postgres.py` (PostgreSQL 17 + `pgvector` HNSW Tier 2 store), and `src/infrapulse/stores/__init__.py` factory selecting by `INFRAPULSE_POSTGRES_DSN`.

## 3. Hybrid Semantic Search and offline IR evaluation gate (CAP-15)

- [x] 3.1 Implement `src/infrapulse/search.py` with Okapi BM25 lexical scoring, deterministic 128-dim `blake2b` hashed dense projector (plus optional `sentence-transformers` adapter), Reciprocal Rank Fusion (`RRF`), and IR metric evaluators (`Recall@5`, `MRR`, `NDCG@5`).
- [x] 3.2 Curate real-project `eval/search_queries.jsonl` (zero synthetic rows) and committed `eval/search_baseline.json` regression thresholds.

## 4. Delta-pinned feature store and MLflow OSS logging (CAP-15)

- [x] 4.1 Implement `src/infrapulse/features.py` exporting versioned ML feature/training Parquet snapshots pinned to exact Delta Lake table versions (`delta_table_version`, SHA-256 checksum) and logging runs to `MLflow OSS` (Tier 2 HTTP REST) with offline JSONL receipts in Tier 1.

## 5. FastAPI, CLI, and static web UI integration (CAP-15)

- [x] 5.1 Wire `src/infrapulse/api.py` HITL review endpoints to `ReviewStore`, add `GET /api/v1/search/hybrid`, update `src/infrapulse/cli.py` (`eval-search`, `export-features`, `search`), and regenerate `docs/openapi.json`.
- [x] 5.2 Export static `search_eval.json` and governance receipts in `src/infrapulse/export.py` and surface Hybrid Semantic Search, IR eval metrics, and governance/lineage receipts in `web/src/` (`npm run build` green).

## 6. Offline tests, verification, and knowledge sync

- [x] 6.1 Implement `tests/test_phase12_ai_search_stores.py` covering Alembic upgrade/downgrade, concurrent `ReviewStore` + audit log, Hybrid Search BM25/dense/RRF ranking, offline IR eval baseline gate, Delta-pinned feature snapshots + offline MLflow receipts, and FastAPI `/api/v1/search/hybrid`.
- [x] 6.2 Run full Tier 1 verification (`uv run ruff check .`, `uv run mypy src`, `uv run pytest -v`, `uv run dbt build --project-dir dbt --profiles-dir dbt`, `bash tool/check_docs.sh`, `bash tool/check_promotion_policy.sh`, `openspec validate --all --strict`, and `npm run build` in `web/`).
- [x] 6.3 Update `.knowledge/raw/`, `.knowledge/wiki/`, `conductor/tracks.md`, and `CAPABILITY-MAP.md` (`CAP-15`), and verify with `check_evidence.py`.
