# 0011: Adopt SQLAlchemy 2.0 and PostgreSQL + pgvector for concurrent HITL state and Hybrid Semantic Search

[ADR-0004](0004-fastapi-v1-rfc7807-and-duckdb-rw-separation.md) serialized FastAPI writes to `human_review_queue` behind a single-process `_WRITE_LOCK = threading.Lock()` around DuckDB. That design works for a single local process but fails under multi-worker concurrent API requests and does not support indexed vector retrieval. In addition, the 9,855 free-text DPWH project descriptions currently lack semantic retrieval, offline information-retrieval (IR) evaluation, and versioned ML dataset lineage.

We will introduce clean `ReviewStore` and `SearchStore` repository protocols backed by **SQLAlchemy 2.0** and **Alembic** migrations. Tier 1 runs zero-daemon against embedded SQLite/DuckDB with a deterministic offline lexical-plus-dense fallback for fast CI, while Tier 2 (`--profile lakehouse`) runs against **PostgreSQL + pgvector** (HNSW index) for concurrent transactional HITL review state, append-only audit logs, and **Hybrid search (Reciprocal Rank Fusion)** combining BM25 lexical scores with dense embeddings (`sentence-transformers`). Feature and training dataset exports will pin exact Delta Lake snapshot versions and log runs to **MLflow OSS**, gated offline by `Recall@5`, `MRR`, and `NDCG@5`.

## Considered options

- **Keep DuckDB with process-level file locks for API OLTP state:** Avoids adding Postgres in Tier 2, but DuckDB is an OLAP engine that does not support concurrent multi-worker transactional row updates cleanly.
- **Add a standalone vector database (Qdrant or Milvus) alongside Postgres:** Adds another container and network hop for fewer than 10,000 documents; `pgvector` inside PostgreSQL keeps transactional HITL rows and embeddings in one ACID store.
- **Pure dense vector search without BM25:** Misses exact DPWH `ContractID`s, barangay names, and PSGC codes that lexical BM25 matches reliably.

## Consequences

- `src/infrapulse/stores/` decouples FastAPI handlers from storage internals so Tier 1 tests stay zero-daemon while Tier 2 proves multi-worker Postgres concurrency.
- `eval/search_queries.jsonl` and `eval/search_baseline.json` enforce deterministic IR regression gates alongside the existing 6-class triage macro F1 gate.
- The static React/ECharts web app keeps its `$0` GitHub Pages deployment while surfacing Hybrid Semantic Search and governance receipts.
