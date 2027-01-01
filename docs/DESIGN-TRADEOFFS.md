# Design tradeoffs: InfraPulse PH

This document records the core engineering tradeoffs, rejected alternatives, failure modes, and scale-out paths behind InfraPulse PH. Formal architectural decisions live in [docs/adr/README.md](adr/README.md) (`ADR-0001` through `ADR-0019`).

## 1. DuckDB + partitioned Parquet vs PostgreSQL, BigQuery, or Spark

- **Decision:** Use embedded `DuckDB` (`DECIMAL(18,2)`) with partitioned Parquet and `delta-rs` in Tier 1, paired with opt-in `PostgreSQL 17 + pgvector` for OLTP review concurrency in Tier 2 and bounded local `PySpark` for distributed parity (`pytest -m spark`).
- **Why:** Analytical scans over `9,855` projects and `11,688` weather rows finish in single-digit milliseconds inside one portable file with `$0` cost and zero daemon setup in CI. `PostgreSQL` excels at concurrent row-level writes (`human_review_queue`), which is why OLTP review state uses SQLAlchemy 2.0 + Alembic (WAL SQLite in Tier 1, `PostgreSQL 17` in Tier 2) rather than forcing concurrent API writes onto DuckDB.
- **Failure mode and scale-out:** DuckDB permits one writer at a time. At `100M+` rows or multi-team concurrent writes, point `dbt/profiles.yml` at ClickHouse, Trino, BigQuery, or Snowflake while keeping the `dbt/` SQL models and Parquet/Delta layout intact.

## 2. Governed `dbt` Gold marts + `obt_flood_control_serving` vs ad-hoc SQL views

- **Decision:** Make `dbt-duckdb` Gold marts (`mart_regional_summary`, `mart_contractor_concentration`, `mart_rainfall_vs_spend`, `dim_contractor_scd2`, `dim_project_status_scd2`, `cum_contractor_annual_awards`, `gold_verified_work_type_overrides`, and `obt_flood_control_serving`) the sole semantic serving source (`src/infrapulse/semantic.py`, `ADR-0013`).
- **Why:** Earlier builds queried Python-defined `v_kpi_*` views in `export.py` and `api.py` while `dbt` built separate Gold models, risking metric drift. Unifying behind `dbt` enforces `75/75` schema and singular assertions (including `assert_obt_matches_fact_centavos.sql`, proving `0.00 PHP` centavo drift) before any BI Parquet, static JSON, API response, or ML feature snapshot is published.
- **Avoiding join fan-out:** Gold keeps `fact_flood_projects` (1 row per project) separate from `fact_weather_daily` (1 row per region-day). Joining Region III's 2024 projects (`524` rows = `PHP 35.25B`) directly to 366 daily weather rows inflates spend `366x` to `PHP 12.90T`. `obt_flood_control_serving` joins only pre-aggregated region-year rainfall rollups, preserving exact contract grain.

## 3. Blocking quarantine vs non-blocking hygiene flags

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/dq-and-hitl-flow-dark.svg">
  <img src="assets/diagrams/dq-and-hitl-flow-light.svg" alt="Decision flowchart showing the 7-rule Data Quality Gate routing blocking errors to quarantine and valid rows to Silver, followed by the 3-tier classification ladder, 4-trigger human-review queue, and Reverse ETL write-back into Gold.">
</picture>

- **Decision:** Isolate blocking arithmetic defects (`missing_primary_key`, `duplicate_global_id`, `invalid_cost`, `invalid_date_order`) into `quarantine_projects` with verbatim `raw_payload` JSON, while promoting real public-sector anomalies (`cost_exceeds_abc`, `has_psgc_region_mismatch`, `has_missing_municipality`) to Silver with explicit boolean flags and `dq_findings` audit rows (`ADR-0002`).
- **Why:** Dropping `770` over-ABC projects or `60` PSGC mismatches would erase billions of pesos from public scrutiny. Conversely, letting negative costs or duplicate IDs into Gold would silently corrupt totals.
- **SLA guardrails:** `--enforce-sla` halts the build if `quarantine_rate_pct > 5.0%` or `silver_rows < 1`, so a broken source file cannot overwrite Gold. The gate runs before Silver, Gold, or project history change. Dagster builds always enforce it.

## 4. Right-sized Tier 2 Docker profiles vs container sprawl

- **Decision:** Split Tier 2 Docker Compose into two focused profiles: `--profile lakehouse` (`PostgreSQL 17 + pgvector`, `Dagster`, `MLflow OSS`, `Apache Superset`, `FastAPI`) and `--profile observability` (`Marquez`, `Prometheus`). Remove any service the application does not use.
- **Why:** Every running container must take part in a real read or write path. `tool/check_stack.sh` proves it in CI by running the pipeline on real fixture rows, then looking for what it left in each service:

| Service | Used for |
|---|---|
| `FastAPI` | Serves the Gold marts, search, and the review queue |
| `PostgreSQL + pgvector` | `human_review_queue` and embeddings, with a schema managed by Alembic |
| `Dagster` | Runs ingest, warehouse, dbt, Delta, exports, and the feature snapshot |
| `MLflow OSS` | Records each feature snapshot run |
| `Apache Superset` | Queries the exported Gold Parquet |
| `Marquez` | Receives lineage from each warehouse build |
| `Prometheus` | Scrapes the API |

- **Removed:** `SeaweedFS`, `OpenTofu`, and `OPA`, because nothing used them ([ADR-0019](adr/0019-remove-seaweedfs-opentofu-and-opa.md)).
- **Why Superset reads Parquet:** Its driver runs DuckDB 1.5, which cannot open the DuckDB 2 file this project writes. Parquet also avoids a file lock between a build and a dashboard.

## 5. Honest separation of Heuristics, Classical Tabular ML, Supervised NLP, and LLMs

- **Decision (`ADR-0014`):** Separate four distinct paradigms rather than labeling regex rules as "AI":
  1. **Classical Tabular ML (`src/infrapulse/ml_risk.py`):** Calibrated `HistGradientBoostingClassifier` that uses only facts known at contract start to predict severe delay (`> 90 days late`). The threshold is chosen on 2023 and tested once on 2024: PR-AUC `0.2083` (95% interval `0.1304` to `0.3158`) vs `0.0907` baseline (`ADR-0015`).
  2. **Tier 0 Heuristic Rules (`triage.py`):** Regex rules, labeled non-ML. The `0.9802` F1 is agreement with rule-derived labels, not accuracy. A blind check with AI-assigned labels gives `89.3%` accuracy (95% interval `83.4%` to `93.3%`).
  3. **Tier 1 Offline Supervised NLP (`triage.py`):** `scikit-learn` TF-IDF (word + char n-grams) + Logistic Regression. It recovers the same rule-derived labels at `0.8825` (5-fold) and `0.8706` (70/30 holdout) F1.
  4. **Tier 2 Pluggable LLM Adapter (`triage.py`):** Optional `Ollama` / Gemini / Anthropic adapter scoped strictly to ambiguous or escalated contracts, guarded by prompt-injection sanitization.
- **Closed-loop feedback:** Resolved `human_review_queue` labels sync back via `infrapulse sync-feedback` into `gold_verified_work_type_overrides` and `eval/feedback_labels.jsonl`.

## 6. Static Gold JSON + local FastAPI vs DuckDB-WASM or free PaaS

- **Decision (`ADR-0005`, `ADR-0007`):** Publish compact Gold JSON (`~1.2 MB` gzipped) for instant `$0` static hosting on GitHub Pages alongside a live FastAPI `/api/v1` service (`docs/openapi.json`, RFC 7807 errors) for local and Docker use, and compile `notebooks/01_flood_control_story.py` to browser-executed Marimo WASM (`--mode run --show-code`).
- **Why:** Free PaaS dynos impose cold-start sleep delays; DuckDB-WASM ships a `~30 MB` binary on first load. Static Gold JSON gives sub-50ms filtering over all `9,855` rows today; above `~50,000` rows, the frontend switches cleanly to paginated `/api/v1/projects` queries.

## 7. Production-readiness gates

Production-grade here means the live static site plus a self-host kit that someone else can run safely, at `$0`. The project is not there yet: two of eight gates are met. A gate is met only when a command proves all of it.

| Gate | Requirement | Status | Proven today | Still missing |
|---|---|---|---|---|
| **Truthful** | Every claim has a test or receipt, and every service has a real caller | Partly met | Point-in-time model evaluation, centavo reconciliation tests, and a check that the pipeline used every service | A person has not checked the 150 AI-assigned labels |
| **Reproducible** | A clean clone passes `make verify` offline, and the containers run the whole pipeline | Met | Offline tests run in CI on Python 3.11 and 3.15, and CI runs the whole pipeline twice in the containers with identical totals | |
| **Scheduled** | The batch runs on a timer, retries, skips unchanged sources, and reports failures | Partly met | The weekly workflow retries, compares the sources with the live site, reuses an unchanged site, and keeps one issue for each outage. Dagster has the same refresh as an option. Tests cover each decision, and reruns of the same files change nothing | It has not run on its timer yet. Started by hand, it reused the unchanged site |
| **Recoverable** | Backup, restore, and rollback are tested | Not met | `make backup-volumes` archives the Docker volumes, and the [runbook](RUNBOOK.md) has restore and rollback steps | No automated restore test |
| **Secure** | Keys, request limits, pinned dependencies, and scans for images and secrets | Partly met | API key (`ADR-0018`), locked dependencies, CodeQL, dependency audits, and GitHub secret scanning | No rate limit, image scan, or hash-pinned actions and images |
| **Observable** | Structured logs, traces that reach somewhere, and tested alerts | Not met | Prometheus scrapes the API | Traces are created but not exported. No alert rules |
| **Tested** | Browser tests run before `dev` merges, with coverage and page-size limits | Partly met | Python, dbt, browser, and WCAG 2.2 AA tests. The browser tests hold for changed source data | Browser tests run only for releases. No coverage or page-size limit |
| **Free** | No paid account or card needed to run, test, or host | Met | CI and the live site use public data and no paid keys | |

Out of scope: several tenants, high availability, single sign-on, and a publicly hosted API.
