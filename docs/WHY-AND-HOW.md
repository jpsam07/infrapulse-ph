# Why and how: InfraPulse PH system design and interview defense guide

This guide answers every core "Why?", "How?", "What if?", and "So what?" question behind InfraPulse PH. Use it both as a technical deep dive for reviewers and as a structured interview defense playbook for system-design, data-engineering, and applied-AI conversations.

## 1. Purpose, name, and real-world business problem

### Why is it named InfraPulse PH?

- **Infra:** Philippine public infrastructure, grounded in `9,855` Department of Public Works and Highways (DPWH) flood-control contracts worth `PHP 547.60B`.
- **Pulse:** Continuous health monitoring across three vital signs: *data integrity* (6-rule DQ gate and quarantine), *fiscal health* (awarded cost vs. Approved Budget variance and contractor HHI concentration), and *climate alignment* (regional spend vs. Open-Meteo historical rainfall).
- **PH:** Anchored to official Philippine public standards, including DPWH project ledgers, Philippine Statistics Authority (PSA) PSGC geographic codes, and regional weather hubs.

### What real-world problems does InfraPulse PH solve?

Public infrastructure portals publish raw spreadsheets that break downstream analytics unless engineered properly:

1. **Silent financial and geographic corruption:** Raw DPWH records mix three incompatible date formats (`epoch ms`, `MM/DD/YYYY`, and `YYYY-MM-DD`), leave `666` municipalities blank or `N/A`, report `60` province-to-region contradictions against official PSA PSGC mappings (for example, `24EE0036` reporting Region IV-B / Isabela where PSGC maps Isabela to Region II), and contain `770` contracts awarded above their Approved Budget for the Contract (`ABC`). Without deterministic contracts and quarantine isolation, dashboards report silently distorted totals.
2. **Climate-to-spend visibility gaps:** Policymakers, civic auditors, and citizens need to verify whether flood-control budgets align with regional precipitation and heavy-rain days (`>= 50 mm`). Joining financial ledgers to `11,688` Open-Meteo daily rainfall observations turns raw weather and budget files into an auditable regional comparison.
3. **Black-box work-type categorization (`64.5%` skew):** `6,352` of `9,855` contracts carry a single catch-all DPWH label (`Construction of Flood Mitigation Structure`). Nobody can tell how much funding went to pumping stations and drainage versus floodwalls, revetments, dredging, slope protection, or dikes without evaluated text classification and human-in-the-loop audit controls.

## 2. Why should anyone care? (Stakeholder value matrix)

| Audience | What they care about | Concrete proof in InfraPulse PH |
|---|---|---|
| **Developers** | Clean module boundaries, reproducibility, zero painful setup, strict typing | `uv` lockfile, `ruff` + `mypy` + `pytest` offline suite, `dbt-duckdb` tests, Docker Compose, clear DAG in [CAPABILITY-MAP.md](../CAPABILITY-MAP.md) |
| **Tech Leads and Staff Engineers** | Failure-mode engineering, explicit tradeoffs, honest scale limits, governance | Schema drift halts before Bronze (`SchemaDriftError`), transactional idempotent upserts, quarantine vs. hygiene split, 5 ADRs, Cloud-to-OSS matrix, and honest production scorecard below |
| **Hiring Managers and Recruiters** | End-to-end ownership, business problem framing, verifiable receipts instead of toy demos | Real `PHP 547.60B` dataset (zero synthetic rows), `0.9802` macro F1 offline eval, WCAG 2.2 AA Light/Dark web app with Playwright E2E, CI/CD, and clear documentation |
| **Civic Analysts and Public Users** | Fast, trustworthy, zero-cost exploration of public flood-control spending without SQL | Instant browser filtering across `9,855` contracts via deterministic faceted comboboxes, SHA-256 provenance proofs, and interactive triage simulation |

## 3. Complete WH-questions and architectural tradeoffs

### Decision 1: Why DuckDB + partitioned Parquet instead of PostgreSQL, BigQuery, or Spark?

- **Why:** Analytical queries over `9,855` projects and `11,688` weather rows run in single-digit milliseconds inside an embedded columnar engine (`DuckDB`) with zero server daemon, zero cloud billing, and native Parquet export.
- **How it works:** `src/infrapulse/warehouse.py` executes Bronze landing, DQ gating, Silver upsert, and Gold star-schema builds inside a single DuckDB database (`data/warehouse/infrapulse.duckdb`), while `src/infrapulse/export.py` writes Hive-partitioned Parquet (`data/exports/{bronze,silver,gold}/`).
- **Compare and contrast:**

| Option | Strengths | Why rejected (or when to switch) |
|---|---|---|
| **DuckDB + Parquet (Chosen)** | Columnar speed, zero cost, offline CI, native SQL + Parquet | Single-node writer; switch when concurrent multi-team writes or multi-TB tables arrive |
| **PostgreSQL** | Strong OLTP concurrency and RBAC | Requires running a database server in local dev/CI; row-oriented storage is slower for analytical scans |
| **BigQuery / Snowflake** | Serverless elastic scale | Requires paid cloud billing accounts, breaking the `$0` OSS guardrail |
| **Apache Spark** | Petabyte distributed compute | Heavy JVM/cluster overhead for a `< 50 MB` dataset |

- **Scale-out path:** At `100M+` rows or multi-team concurrency, keep the exact same SQL models (`dbt/`) and Parquet lakehouse layout, swap the DuckDB target profile in `dbt/profiles.yml` for Snowflake/BigQuery/ClickHouse/Trino, and move `data/exports/` to S3/GCS with Apache Iceberg.

### Decision 2: Why Medallion (Bronze / Silver / Gold) + Star Schema instead of One Big Table (OBT)?

- **Why:** Separating raw landing (`Bronze`), cleansed/deduplicated entities (`Silver`), and dimensional marts (`Gold`) guarantees replayability without re-downloading upstream sources and keeps grain explicit (`fact_flood_projects` is 1 row per `global_id`; `fact_weather_daily` is 1 row per `region_key` + `weather_date`).
- **Compare and contrast:** An OBT mixes project grain and daily weather grain, risking fan-out double-counting of `contract_cost_php` when joined directly to daily rainfall. A Star Schema (`dim_location_psgc`, `dim_contractor`, `dim_date`) prevents join fan-out and feeds both BI tools and compact web exports cleanly.
- **Failure recovery:** If a pipeline crashes mid-run after Bronze landing, `meta_pipeline_runs` logs `FAILED`, Silver remains at its prior consistent transaction, and re-running `infrapulse build --batch-id <id>` deletes only that batch in Bronze and upserts Silver by `global_id` with zero duplicates (`test_failure_and_idempotent_rerun_produces_zero_duplicates`).

### Decision 3: Why split blocking Quarantine from non-blocking Hygiene Flags?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/dq-and-hitl-flow-dark.svg">
  <img src="assets/diagrams/dq-and-hitl-flow-light.svg" alt="Decision flowchart showing the 6-rule Data Quality Gate routing blocking errors to quarantine and valid rows to Silver, followed by the 6-class AI triage classifier and 4-trigger human-review escalation policy.">
</picture>

- **Why:** Not all anomalies are equal. A missing primary key, duplicate `GlobalID`, negative/zero cost, or `completion_date < start_date` mathematically breaks KPIs, so it **must** be blocked into `quarantine_projects` with its verbatim `raw_payload` JSON. Conversely, `cost_exceeds_abc` (`770` rows), `psgc_region_province_mismatch` (`60` rows), and `missing_municipality` (`666` rows) are **real-world civic audit signals**. Dropping them would hide the exact anomalies analysts need to investigate.
- **How it works:** Blocking `ERROR` rules isolate rows before Silver; non-blocking `WARN` and `INFO` rules promote the row with explicit boolean flags (`has_psgc_region_mismatch`, `has_missing_municipality`) and log rows in `dq_findings`. ADR-0002 SLA gates fail the build if `quarantine_rate_pct > 5.0%` or `silver_rows < 1`.

### Decision 4: Why pair Python `warehouse.py` with `dbt-duckdb`?

- **Why:** Python (`warehouse.py` + `contracts.py`) excels at pre-ingestion schema-drift checks (`SchemaDriftError`), cryptographic SHA-256 manifest verification, row-level raw JSON quarantine serialization, and atomic crash recovery. `dbt-duckdb` excels at modular SQL transformations (`dbt_staging`, `dbt_marts`), declarative schema tests (`unique`, `not_null`, `relationships`), singular SQL business assertions, and SQL lineage graphs (`21` tests verified offline).
- **Compare and contrast:** Doing everything in pure Python hides SQL lineage and skips standard analytics-engineering workflows; doing everything in dbt loses pre-Bronze schema drift protection and transactional raw JSON quarantine capture.

### Decision 5: Why Pydantic v2 + SQL Assertions instead of Great Expectations or Soda?

- **Why:** Great Expectations adds a heavy dependency graph and verbose YAML/checkpoint boilerplate for checks that Pydantic v2 models (`ProvenanceManifest`, `ProjectRowContract`) and DuckDB SQL assertions express with strict static typing (`mypy`), millisecond execution, and zero external SaaS dependencies.
- **How it works:** `src/infrapulse/contracts.py` validates incoming CSV headers before Bronze load, enforces SHA-256 hex digest formats, runs SQL invariants, and writes an auditable scorecard row to `meta_dq_runs` on every run.

### Decision 6: Why a Deterministic Offline Classifier + Pluggable LLM Adapter + 4-Trigger HITL instead of calling an LLM on all 9,855 rows?

- **Why:** Calling a paid LLM API on every CI run breaks offline reproducibility, adds unpredictable cost and latency, and violates the `$0` zero-key guardrail. Worse, letting an uncalibrated model auto-label `PHP 100M+` public infrastructure contracts creates unacceptable audit risk.
- **How it works (`ADR-0003`):**
  1. **Balanced real evaluation set:** `150` real DPWH projects (`25` per class across 6 structural categories) hand-verified in `eval/labeled_projects.jsonl`.
  2. **Deterministic offline baseline + pluggable LLM adapter:** `src/infrapulse/triage.py` delivers `0.9802` macro F1 and `0.1364` ECE completely offline, while supporting optional `GEMINI_API_KEY`, `OLLAMA_HOST`, or `ANTHROPIC_API_KEY` adapters behind the same typed contract.
  3. **Regression gate:** `infrapulse eval --check-baseline eval/baseline.json` fails CI if macro or weighted F1 drops by more than `0.01`.
  4. **4-trigger Human-in-the-Loop (HITL) policy:** Any record with confidence `< 0.80`, `PSGC mismatch`, `cost > ABC`, or `contract_cost_php >= PHP 100M` routes automatically to `human_review_queue` (`28.67%` escalation rate on the eval set).

### Decision 7: Why Static Gold JSON on GitHub Pages + Local FastAPI `/api/v1` instead of DuckDB-WASM or a Free PaaS Backend?

- **Why:** Free PaaS tiers (Render, Fly, Railway) impose cold-start sleep delays or credit-card caps, while DuckDB-WASM downloads a `~30 MB` WebAssembly bundle on first paint. Exporting compact indexed Gold JSON (`~1.2 MB` gzipped) lets GitHub Pages load instantaneously at `$0` forever with instant client-side filtering across all `9,855` projects.
- **Why keep FastAPI `/api/v1` too?** Production teams still need a typed REST API (`GET /api/v1/kpis/*`, `GET /api/v1/projects`, `POST /api/v1/triage`, `PATCH /api/v1/review-queue/{id}`) with RFC 7807 (`application/problem+json`) errors, OpenAPI 3.1 (`docs/openapi.json`), and DuckDB read-only vs. serialized-write connection locking. Removing the confusing `API toggle` from the public web navbar keeps the portfolio app clean while preserving FastAPI as a first-class local and Docker service.

### Decision 8: Why Faceted ARIA Comboboxes and Live ISO 4217 Currency Formatting in React + ECharts?

- **Why not Streamlit or raw free-text search?** Streamlit makes WCAG 2.2 AA accessibility, custom dual-theme design tokens, and sub-50ms client-side faceted search harder to control. Meanwhile, a plain text box over `9,855` records invites typos and zero-result dead ends.
- **How it works:**
  - `ProjectsView.tsx` cross-filters `Province` (`98`), `Contractor` (`2,409`), `ContractID` (`9,698`), and `Description` (`9,713`) comboboxes dynamically against active filters and shows live hit counts (`(N)`) on every option so every selection is guaranteed to exist.
  - `AiTriageView.tsx` formats `ABC (PHP)` and `Contract cost (PHP)` live as `PHP 95,000,000` (ISO 4217, up to 2 decimal places) while preserving caret position across typing and paste events.
  - Both Light Mode (`Warm Stone Paper`) and Dark Mode (`Archival Warm Slate`) run on semantic CSS variables with an anti-FOUC inline script and reactive ECharts palettes verified by Playwright E2E tests.

## 4. Honest production-readiness scorecard

Senior engineers respect candor about what is production-grade today versus what enterprise multi-tenant scale adds:

| Dimension | Production-grade today in InfraPulse PH | What enterprise multi-tenant scale adds |
|---|---|---|
| **Ingestion & provenance** | SHA-256 manifests, license tracking, schema-drift fail-fast before Bronze | Streaming CDC / webhook ingestion, schema registry (Confluent / Glue) |
| **Storage & modeling** | Transactional DuckDB Medallion, idempotent upsert, `dbt-duckdb` + 21 tests, partitioned Parquet | Cloud object store (S3/GCS) + Iceberg/Delta catalog, distributed MPP warehouse |
| **Data quality & observability** | 6-rule DQ gate, quarantine DLQ with raw JSON, `meta_dq_runs` SLA enforcement, column lineage | OpenTelemetry metrics, Prometheus/Grafana alerts, PagerDuty/Slack SLA notifications |
| **Orchestration & CI/CD** | GitHub Actions CI + scheduled refresh, Docker multi-stage build, branch promotion policy gate | Airflow / Dagster / Temporal with backfill UI, sensor dependencies, and retry queues |
| **Security & API** | Typed FastAPI `/api/v1`, RFC 7807 errors, DuckDB R/W lock separation, zero committed secrets | OAuth2 / OIDC RBAC, rate limiting, API gateway WAF, KMS secret rotation |
| **Applied AI governance** | 150-row real stratified eval set, macro F1 regression gate, ECE calibration, 4-trigger HITL queue | Online drift monitoring, shadow deployments, human-label active learning loop |

## 5. Interview quick-reference playbook

### 30-second pitch

"InfraPulse PH is an open-source, end-to-end data engineering and applied-AI platform built on `9,855` real Philippine DPWH flood-control contracts worth `PHP 547.60B`. It enforces SHA-256 provenance and Pydantic schema contracts, runs a transactional DuckDB medallion pipeline with a 6-rule data quality gate and quarantine, models Silver and Gold marts in `dbt-duckdb`, resolves a 64.5% generic work-type label skew at `0.9802` macro F1 with 4-trigger human-in-the-loop escalation, and serves both a typed FastAPI service and a zero-cost dual-theme React and ECharts civic ledger."

### 2-minute architecture walkthrough

1. **Problem:** Real DPWH records have mixed date encodings, 60 PSA PSGC geographic contradictions, 770 contracts over budget, and 64.5% generic work-type labels.
2. **Ingestion and contracts:** `fetch.py` captures SHA-256 digests; `contracts.py` halts on schema drift before Bronze landing.
3. **Warehouse and DQ:** `warehouse.py` isolates blocking errors to `quarantine_projects`, promotes valid rows idempotently by `global_id` with hygiene flags, and logs SLA outcomes in `meta_dq_runs`. `dbt-duckdb` runs 6 SQL models and 21 tests.
4. **Applied AI and serving:** `triage.py` + `eval.py` classify 6 structural work types offline with regression gating and escalate high-risk contracts (`>= PHP 100M`, over ABC, PSGC mismatch, or `< 0.80` confidence) to human review. `export.py` outputs Parquet, BI CSVs, lineage JSON, and compact Gold JSON for GitHub Pages alongside FastAPI `/api/v1`.

### Hard follow-up questions and crisp answers

1. **"What happens if the pipeline crashes halfway through a run?"**
   `meta_pipeline_runs` marks the run `FAILED` while Silver stays at its last committed transaction. Re-running with the same `batch_id` cleans only that batch in Bronze and upserts Silver keyed by `global_id`, yielding zero duplicates (verified by `test_failure_and_idempotent_rerun_produces_zero_duplicates`).
2. **"Why didn't you drop the 770 over-ABC or 60 PSGC-mismatch rows?"**
   Because those are real-world audit signals, not schema corruption. Blocking rules isolate rows that break math or identity (`cost <= 0`, missing PK, inverted dates); hygiene rules preserve auditable anomalies with explicit flags.
3. **"How do you prevent an upstream CSV rename from silently producing nulls?"**
   `REQUIRED_BETTERGOV_COLUMNS` in `contracts.py` checks headers before Bronze ingestion and raises `SchemaDriftError` immediately, documented in `docs/RUNBOOK.md`.
4. **"Why is your offline AI classifier deterministic instead of always calling an LLM?"**
   Determinism guarantees zero-cost, zero-key, repeatable CI regression gating against `eval/baseline.json`. The adapter pattern lets operators enable Gemini, Ollama, or Claude at runtime while still enforcing the exact same 4-trigger human-review safety net.
5. **"How would you scale this to 100 million contracts?"**
   Keep the exact medallion separation, dbt SQL models, and Parquet contracts; replace local filesystem with S3 + Iceberg, DuckDB with Snowflake/BigQuery/ClickHouse, GitHub Actions cron with Dagster/Airflow incremental watermarks, and static JSON with API-backed pagination and Redis caching.
6. **"How do you prevent SQL or XSS regressions in the web and API layers?"**
   FastAPI uses parameterized DuckDB queries and Pydantic request validation with RFC 7807 error responses; the static React app escapes all rendered strings via JSX and runs Playwright desktop and mobile E2E tests checking zero console errors and WCAG 2.2 AA semantics.
