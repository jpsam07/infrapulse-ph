## Context

Phase 12 implements `CAP-15` ([ADR-0011](../../../../docs/adr/0011-sqlalchemy-postgres-pgvector-oltp-and-hybrid-search.md)) on top of Phase 10's Delta Lake / `DECIMAL(18, 2)` lakehouse core and Phase 11's FastAPI telemetry and composable Docker Compose `--profile lakehouse` stack (`postgres` with `pgvector/pgvector:pg17` and `mlflow` at `v2.19.0` are already defined in `docker-compose.yml`).

Every component follows the Two-Tier Execution Contract:
- **Tier 1 (default, `$0`, offline, `< 15s` CI):** Embedded SQLite via SQLAlchemy 2.0 + Alembic for `ReviewStore` and `SearchStore`, deterministic hashed lexical/dense Hybrid Semantic Search with RRF, offline IR eval gate (`Recall@5`, `MRR`, `NDCG@5`), Delta-pinned Parquet feature snapshots with local JSONL MLflow receipts, and static React/ECharts web UI on GitHub Pages.
- **Tier 2 (opt-in local parity via `--profile lakehouse`):** `PostgreSQL 17 + pgvector` HNSW index for concurrent transactional HITL review state and vector retrieval, optional `sentence-transformers` embeddings, and live `MLflow OSS` HTTP tracking (`http://localhost:5001`).

## Goals / Non-Goals

**Goals:**
- Decouple FastAPI HITL review state from DuckDB `_WRITE_LOCK` via SQLAlchemy 2.0 + Alembic `ReviewStore` with append-only `review_audit_log`.
- Deliver `SearchStore` and `src/infrapulse/search.py` implementing BM25 + dense cosine similarity + Reciprocal Rank Fusion (`RRF`), with exact `ContractID` / barangay precision and semantic recall.
- Build a curated real-project IR evaluation set (`eval/search_queries.jsonl`) and committed baseline (`eval/search_baseline.json`) enforcing `Recall@5`, `MRR`, and `NDCG@5` in CI.
- Deliver `src/infrapulse/features.py` exporting Delta-version-pinned feature/training Parquet snapshots and logging parameters/metrics to `MLflow OSS` (live HTTP in Tier 2, deterministic JSONL receipt in Tier 1).
- Expose `GET /api/v1/search/hybrid` in FastAPI (`docs/openapi.json` updated) and surface Hybrid Semantic Search + IR/governance receipts in `web/src/` while keeping GitHub Pages `$0` static.

**Non-Goals:**
- No standalone vector database (Qdrant, Milvus, Weaviate); `pgvector` inside PostgreSQL keeps transactional HITL rows and embeddings in one ACID store per ADR-0011.
- No mandatory PyTorch or HuggingFace weight downloads in Tier 1 CI; `sentence-transformers` stays strictly opt-in in a Tier 2 dependency group.
- No executive packaging, Rosetta Stone/FinOps TCO, Archify SVG regeneration, or `tech-resources` Obsidian sync in this phase (deferred to Phase 13, `CAP-16`).

## Decisions

1. **Dual-dialect SQLAlchemy 2.0 + Alembic schema (`alembic/`):** Use SQLAlchemy 2.0 ORM tables for `human_review_queue`, `review_audit_log`, and `project_embeddings`. On PostgreSQL, store embeddings in a `pgvector` `VECTOR(128)` column with an HNSW cosine index (`vector_cosine_ops`); on SQLite (Tier 1), store normalized float vectors as compact JSON text (`embedding_json`) so the exact same Alembic migration revision (`0001_initial_review_and_embeddings.py`) runs and tests cleanly in both dialects.
2. **Deterministic Tier 1 dense projector (128 dimensions):** To keep Tier 1 100% offline, fast, and deterministic with zero external weights, compute 128-dimensional L2-normalized feature-hashed character trigrams and domain-synonym-expanded word n-grams (using `blake2b` stable hashing rather than Python's salted `hash()`). Fuse BM25 (Okapi BM25 with `k1=1.5`, `b=0.75`) and dense cosine ranks via RRF (`k=60`). When `INFRAPULSE_EMBEDDING_PROVIDER=sentence-transformers` is enabled in Tier 2, delegate vector encoding to `sentence-transformers` transparently behind the same `EmbeddingProvider` protocol.
3. **Zero-bloat MLflow tracking transport:** Rather than pulling heavy `mlflow` server dependencies into Tier 1 core, `src/infrapulse/features.py` posts experiment runs to `MLFLOW_TRACKING_URI` via lightweight `httpx` REST calls (`/api/2.0/mlflow/runs/create`, `/log-batch`, `/update`) when configured and reachable, and always writes a deterministic JSONL receipt locally (`data/mlflow/runs.jsonl` or caller-specified path). Optional `mlflow-skinny` remains available in the Tier 2 `ml` dependency group.
4. **Backward-compatible `create_app()` wiring:** `create_app(db_path=..., review_store=..., search_store=...)` accepts optional injected stores for isolated unit tests and defaults to a sidecar SQLite file next to `db_path` (e.g., `<db_stem>_oltp.sqlite3`) when `INFRAPULSE_POSTGRES_DSN` is unset, ensuring existing Phase 4 and Phase 11 API tests remain green without modification.
5. **Static `$0` web search and receipts:** Export compact `web/public/data/search_eval.json` (IR metrics, sample benchmark queries, and governance/lineage/Delta/OPA summary receipts) during `infrapulse export-bi`. In `web/src/`, add a Hybrid Semantic Search panel (using the exported `projects.json` corpus with client-side BM25 + n-gram cosine RRF, or live `/api/v1/search/hybrid` if an API URL is configured) and display IR eval + governance receipts in `AiTriageView.tsx` / `DataQualityView.tsx`.

## Risks / Trade-offs

- **SQLite concurrent write contention in Tier 1 multi-threaded tests:** SQLite locks the database file during writes. Mitigation: enable `PRAGMA journal_mode=WAL`, `PRAGMA busy_timeout=5000`, and short SQLAlchemy transactions in `EmbeddedReviewStore`, while Tier 2 PostgreSQL uses MVCC + `SELECT ... FOR UPDATE`.
- **IR benchmark overfitting on small fixture sets:** If `eval/search_queries.jsonl` only contains exact `ContractID` lookups, dense retrieval is untested. Mitigation: include a balanced mix of exact identifier/barangay queries (testing BM25 precision) and natural-language domain/infrastructure queries (testing lexical + dense RRF recall) grounded strictly in real rows from `eval/labeled_projects.jsonl`.
- **Web bundle size and accessibility:** Adding search and governance cards must not regress bundle budgets or WCAG 2.2 AA contrast/keyboard rules. Mitigation: keep client-side search logic pure TypeScript (< 150 lines, zero new npm dependencies) and run `npm run build` plus typecheck.
