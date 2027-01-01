# applied-ai-search-and-pgvector Specification

## Purpose
Provide transactional SQLAlchemy 2.0 + Alembic storage for human-in-the-loop (HITL) review queues and vector embeddings (embedded zero-daemon in Tier 1, `PostgreSQL + pgvector` in Tier 2), Hybrid Semantic Search (BM25 + dense embeddings + Reciprocal Rank Fusion) gated by offline IR metrics (`Recall@5`, `MRR`, `NDCG@5`), versioned Delta-pinned feature/training snapshots logged to `MLflow OSS`, and static web app integration.

## Requirements

### Requirement: Repository protocols and Alembic schema migrations for OLTP state
The system SHALL define `ReviewStore` and `SearchStore` repository protocols under `src/infrapulse/stores/` backed by SQLAlchemy 2.0 models and Alembic migrations (`alembic/`) managing `human_review_queue`, append-only `review_audit_log`, and `project_embeddings`.

#### Scenario: Alembic migrations upgrade cleanly in Tier 1 offline SQLite
- **WHEN** `alembic upgrade head` executes against an empty temporary SQLite database in offline tests
- **THEN** `human_review_queue`, `review_audit_log`, and `project_embeddings` tables and indexes are created with zero errors and support downgrade/re-upgrade idempotently

#### Scenario: Review queue writes record append-only audit history
- **WHEN** a project is enqueued via `ReviewStore.enqueue()` and later resolved via `ReviewStore.resolve()`
- **THEN** `human_review_queue` transitions from `pending` to `resolved`, two immutable events (`enqueued` and `resolved`) are recorded in `review_audit_log` with timestamps and reviewer metadata, and concurrent calls do not lose updates

#### Scenario: Store factory selects backend from environment contract
- **WHEN** `INFRAPULSE_POSTGRES_DSN` is unset in Tier 1
- **THEN** the store factory instantiates the embedded SQLite `ReviewStore` and `SearchStore` without requiring a running PostgreSQL server, and when `INFRAPULSE_POSTGRES_DSN` is set in Tier 2 it instantiates the PostgreSQL + `pgvector` HNSW store

### Requirement: Hybrid Semantic Search with BM25, dense embeddings, and RRF
The system SHALL implement `src/infrapulse/search.py` combining BM25 lexical retrieval and dense cosine similarity via Reciprocal Rank Fusion (`RRF`), with a deterministic zero-network embedding projector in Tier 1 and an optional `sentence-transformers` + `pgvector` backend in Tier 2.

#### Scenario: Exact contract identifier and barangay queries rank top-1 via BM25 fusion
- **WHEN** a user searches for an exact real DPWH `ContractID` or barangay/municipality name in the real-project corpus
- **THEN** Hybrid Semantic Search returns the matching real project at rank 1 with populated `bm25_rank`, `dense_rank`, and `rrf_score` fields

#### Scenario: Conceptual flood-control queries retrieve semantically related works
- **WHEN** a user searches with plain-English domain phrasing (such as slope stabilization, river dike rehabilitation, or drainage outfall)
- **THEN** RRF fuses lexical and dense rankings to return relevant real DPWH contracts in the top 5 results deterministically across repeated runs

### Requirement: Offline IR evaluation benchmark and regression gate
The system SHALL maintain a curated real-project IR query benchmark (`eval/search_queries.jsonl`, zero synthetic rows) and committed baseline (`eval/search_baseline.json`) measuring `Recall@5`, `MRR`, and `NDCG@5`, and SHALL fail evaluation checks if any metric regresses beyond configured tolerance.

#### Scenario: Offline IR evaluation meets committed baseline thresholds
- **WHEN** `infrapulse eval-search` or the offline pytest IR suite runs against `eval/search_queries.jsonl`
- **THEN** computed `Recall@5`, `MRR`, and `NDCG@5` are deterministic and meet or exceed the thresholds recorded in `eval/search_baseline.json`

### Requirement: Delta-pinned feature snapshots and MLflow OSS logging
The system SHALL implement `src/infrapulse/features.py` to export versioned ML feature and training Parquet snapshots pinned to an exact Delta Lake table version (`delta_table_version`, `delta_table_path`, and SHA-256 checksum) and log run metadata, parameters, and metrics to `MLflow OSS` when configured, falling back to an offline JSONL receipt in Tier 1.

#### Scenario: Feature snapshot pins exact Delta Lake version and writes offline MLflow receipt
- **WHEN** `export_feature_snapshot()` runs against a materialized Gold Delta table in Tier 1 offline mode
- **THEN** it writes a versioned Parquet snapshot with exact row count, `delta_table_version`, and SHA-256 digest, and appends a structured run receipt to the local MLflow JSONL log without requiring a running MLflow server

### Requirement: FastAPI hybrid search endpoint and static web UI integration
The system SHALL expose `GET /api/v1/search/hybrid` in `src/infrapulse/api.py` backed by `SearchStore` (with RFC 7807 errors, OpenTelemetry spans, and Prometheus metrics), update `docs/openapi.json`, and surface Hybrid Semantic Search, IR eval receipts, and governance/lineage receipts in the static `$0` React/ECharts web app (`web/src/`).

#### Scenario: FastAPI hybrid search endpoint returns structured ranked results
- **WHEN** a client requests `GET /api/v1/search/hybrid?q=revetment&limit=5` against a built warehouse
- **THEN** the API returns HTTP 200 with up to 5 ranked contracts containing `contract_id`, `rrf_score`, `bm25_rank`, `dense_rank`, and region metadata, and invalid parameters return RFC 7807 `application/problem+json`

#### Scenario: Static web app displays Hybrid Semantic Search and governance receipts offline
- **WHEN** static Gold JSON receipts are exported and the React app builds (`npm run build`)
- **THEN** the web app renders client-side Hybrid Semantic Search over exported project metadata alongside IR eval (`Recall@5`, `MRR`, `NDCG@5`) and governance/lineage receipts with zero backend requirement

### Requirement: Versioned PostgreSQL schema on start
The system SHALL create and upgrade the Tier 2 PostgreSQL schema through recorded migrations before the API accepts requests, and SHALL adopt databases created by earlier versions without losing rows.

#### Scenario: Empty database
- **WHEN** the API starts with an empty PostgreSQL database
- **THEN** all tables, indexes, and the vector column exist, and the applied migration is recorded

#### Scenario: Database from an earlier version
- **WHEN** the API starts with a database that has review rows but no migration record and no vector column
- **THEN** the rows are unchanged, the vector column and index exist, and the applied migration is recorded

#### Scenario: Migration failure
- **WHEN** a migration fails
- **THEN** the API does not start, and the container reports an unhealthy or exited state

### Requirement: Container runs reach experiment tracking
The system SHALL record feature snapshot runs from the Tier 2 pipeline in the `MLflow` service.

#### Scenario: Feature snapshot logged by the pipeline
- **WHEN** the Tier 2 pipeline exports a feature snapshot while `MLflow` is running
- **THEN** `MLflow` lists a finished run that carries the snapshot's Delta table version
