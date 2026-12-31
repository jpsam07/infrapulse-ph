# 3-minute presenter walkthrough script (Loom)

**Goal:** Demonstrate InfraPulse PH end to end in 180 seconds, proving real public data rigor, financial accuracy, applied-AI evaluation, and Two-Tier 100% FOSS engineering without hand-waving.

## Pre-recording checklist (30 seconds before hitting record)

1. Open two browser tabs side by side:
   - Tab 1: Live civic-ledger web app (`https://jpsam07.github.io/infrapulse-ph/` or local `http://127.0.0.1:5173`) on the `Story` tab.
   - Tab 2: Live browser-executed Marimo WASM notebook (`https://jpsam07.github.io/infrapulse-ph/notebook/`).
2. Open a clean terminal in `/Users/joaquinsamson/Dev/infrapulse-ph` with font size 16pt.
3. Optional: keep `web/public/diagrams/end-to-end-dataflow.html` open in Tab 3 for the architecture zoom.

---

## Timed script (`0:00` to `3:00`)

### 0:00 to 0:30: The problem and `$0` live product
- **Screen:** Tab 1 (`Story` tab -> `Overview` tab). Toggle Light (`Warm Stone Paper`) and Dark (`Archival Warm Slate`) themes briefly.
- **Spoken cue:**
  > "InfraPulse PH audits 9,855 real Philippine DPWH flood-control contracts worth 547.60 billion pesos on a 100% free open-source stack. Raw public procurement files contain broken dates, 60 impossible province-region pairs, 116 contracts more than 1% over budget, and a 64.5% generic work-type label wall. Instead of hiding those flaws or paying thousands a month for cloud services, InfraPulse PH turns them into an auditable lakehouse, evaluated AI triage system, and WCAG 2.2 AA public ledger hosted at zero dollars on GitHub Pages."

### 0:30 to 1:10: Financial integrity, Delta/Iceberg, and dbt marts
- **Screen:** Terminal. Run one compact verification command:
  ```bash
  uv run dbt build --project-dir dbt --profiles-dir dbt
  ```
- **Spoken cue:**
  > "Under the hood, InfraPulse PH enforces a Two-Tier Execution Contract. Tier 1 runs completely offline in under 15 seconds with DuckDB, dbt-duckdb, ODCS v3 YAML data contracts, dlt incremental merge ingestion, and zero-JVM Delta Lake via delta-rs with zero-duplication Iceberg v2 metadata export. Every peso is stored as exact DECIMAL(18,2), reconciling Bronze equals Silver plus Quarantine to exact 0.00 PHP centavo drift across all 9,855 contracts. Here, dbt passes 46 out of 46 checks, including real-data SCD Type 2 history tables and a sequential 2018-to-2025 cumulative contractor mart."

### 1:10 to 1:55: Evaluated AI triage, Hybrid Semantic Search, and OLTP auditability
- **Screen:** Tab 1 (`Projects` explorer -> type a conceptual query like `slope stabilization` or exact ID `24EE0036`, then click `AI Triage Lab`). Run in terminal:
  ```bash
  uv run infrapulse eval --check-baseline eval/baseline.json
  uv run infrapulse eval-search
  ```
- **Spoken cue:**
  > "To break the 64.5% generic label wall safely, we built a 6-class classifier evaluated on 150 stratified real projects at 0.9802 macro F1, paired with a 4-trigger human-in-the-loop escalation queue backed by SQLAlchemy 2.0 and Alembic migrations with an append-only audit log. Instead of guessing on vague titles, it routes uncertain or high-value contracts to human review. We also added Hybrid Semantic Search combining Okapi BM25 and 128-dimensional dense vectors via Reciprocal Rank Fusion, gated offline at 1.0 Recall@5, MRR, and NDCG@5, with ML feature snapshots pinned directly to Delta Lake table versions."

### 1:55 to 2:30: Governance, chaos recovery, and Tier 2 parity
- **Screen:** Tab 3 (`end-to-end-dataflow.html` interactive Archify diagram) and Tab 1 (`Data Quality` tab showing governance receipts). Run in terminal:
  ```bash
  uv run pytest tests/test_chaos_recovery.py -v
  ```
- **Spoken cue:**
  > "Production rigor means proving failure recovery, not just happy paths. Our chaos suite injects AWAP publish failures, poison-pill rows, and Bronze crashes to prove prior Gold tables stay intact while emitting runtime OpenLineage FAIL events. OPA Rego policies enforce role-based column masking, OpenTofu declares SeaweedFS buckets, and FastAPI exports OpenTelemetry spans and Prometheus metrics. When a team needs multi-user parity, one Docker Compose command spins up Tier 2 with SeaweedFS, PostgreSQL 17 plus pgvector, Dagster, MLflow OSS, Unity Catalog OSS, and Marquez, plus bounded local PySpark batch and streaming parity."

### 2:30 to 3:00: Browser WASM notebook and closing verification
- **Screen:** Tab 2 (Live Marimo WASM `/notebook/` scrolling past interactive ECharts visuals), then terminal running:
  ```bash
  make verify
  ```
- **Spoken cue:**
  > "Finally, stakeholders can inspect the full 6-chapter statistical EDA directly in the browser via our Marimo WebAssembly notebook with nine interactive ECharts charts and zero backend servers. One command, `make verify`, runs Ruff, all 42 offline Tier 1 tests, doc and link gates, branch policy checks, and strict OpenSpec validation. Everything is reproducible, auditable, and 100% open source."

---

## Quick command appendix

- **Tier 1 full verification (`< 15s`, offline):** `make verify`
- **Tier 2 lakehouse parity (`--profile lakehouse`):** `make lakehouse-up`
- **Tier 2 governance add-on (`--profile governance`):** `make governance-up`
- **Bounded local PySpark parity (Java 17):** `make spark-test`
- **Executive brief & FinOps TCO:** [docs/EXECUTIVE-BRIEF.md](EXECUTIVE-BRIEF.md), [docs/ROSETTA-STONE-FINOPS.md](ROSETTA-STONE-FINOPS.md)
