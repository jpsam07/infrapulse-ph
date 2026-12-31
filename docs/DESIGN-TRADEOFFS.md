# Design tradeoffs: InfraPulse PH

This document records the core engineering tradeoffs, rejected alternatives, failure modes, and scale-out paths behind InfraPulse PH. Formal architectural decisions live in [docs/adr/README.md](adr/README.md) (`ADR-0001` through `ADR-0015`).

## 1. DuckDB + partitioned Parquet vs PostgreSQL, BigQuery, or Spark

- **Decision:** Use embedded `DuckDB` (`DECIMAL(18,2)`) with partitioned Parquet and `delta-rs` in Tier 1, paired with opt-in `PostgreSQL 17 + pgvector` for OLTP review concurrency in Tier 2 and bounded local `PySpark` for distributed parity (`pytest -m spark`).
- **Why:** Analytical scans over `9,855` contracts and `11,688` weather rows finish in single-digit milliseconds inside one portable file with `$0` cost and zero daemon setup in CI. `PostgreSQL` excels at concurrent row-level writes (`human_review_queue`), which is why OLTP review state uses SQLAlchemy 2.0 + Alembic (WAL SQLite in Tier 1, `PostgreSQL 17` in Tier 2) rather than forcing concurrent API writes onto DuckDB.
- **Failure mode and scale-out:** DuckDB permits one writer at a time. At `100M+` rows or multi-team concurrent writes, point `dbt/profiles.yml` at ClickHouse, Trino, BigQuery, or Snowflake while keeping the `dbt/` SQL models and Parquet/Delta layout intact.

## 2. Governed `dbt` Gold marts + `obt_flood_control_serving` vs ad-hoc SQL views

- **Decision:** Make `dbt-duckdb` Gold marts (`mart_regional_summary`, `mart_contractor_concentration`, `mart_rainfall_vs_spend`, `dim_contractor_scd2`, `dim_project_status_scd2`, `cum_contractor_annual_awards`, `gold_verified_work_type_overrides`, and `obt_flood_control_serving`) the sole semantic serving source (`src/infrapulse/semantic.py`, `ADR-0013`).
- **Why:** Earlier builds queried Python-defined `v_kpi_*` views in `export.py` and `api.py` while `dbt` built separate Gold models, risking metric drift. Unifying behind `dbt` enforces `61/61` schema and singular assertions (including `assert_obt_matches_fact_centavos.sql`, proving `0.00 PHP` centavo drift) before any BI Parquet, static JSON, API response, or ML feature snapshot is published.
- **Avoiding join fan-out:** Gold keeps `fact_flood_projects` (1 row per contract) separate from `fact_weather_daily` (1 row per region-day). Joining Region III's 2024 contracts (`524` rows = `PHP 35.25B`) directly to 366 daily weather rows inflates spend `366x` to `PHP 12.90T`. `obt_flood_control_serving` joins only pre-aggregated region-year rainfall rollups, preserving exact contract grain.

## 3. Blocking quarantine vs non-blocking hygiene flags

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/dq-and-hitl-flow-dark.svg">
  <img src="assets/diagrams/dq-and-hitl-flow-light.svg" alt="Decision flowchart showing the 7-rule Data Quality Gate routing blocking errors to quarantine and valid rows to Silver, followed by the 3-tier classification ladder, 4-trigger human-review queue, and Reverse ETL write-back into Gold.">
</picture>

- **Decision:** Isolate blocking arithmetic defects (`missing_primary_key`, `duplicate_global_id`, `invalid_cost`, `invalid_date_order`) into `quarantine_projects` with verbatim `raw_payload` JSON, while promoting real public-sector anomalies (`cost_exceeds_abc`, `has_psgc_region_mismatch`, `has_missing_municipality`) to Silver with explicit boolean flags and `dq_findings` audit rows (`ADR-0002`).
- **Why:** Dropping `770` over-ABC contracts or `60` PSGC mismatches would erase billions of pesos from public scrutiny. Conversely, letting negative costs or duplicate IDs into Gold would silently corrupt totals.
- **SLA guardrails:** `--enforce-sla` halts the build if `quarantine_rate_pct > 5.0%` or `silver_rows < 1`, preventing silent upstream breakage from overwriting Gold (protected by AWAP atomic staging swaps).

## 4. Right-sized Tier 2 Docker profiles vs container sprawl

- **Decision:** Split Tier 2 Docker Compose into two focused, end-to-end wired profiles: `--profile lakehouse` (`SeaweedFS`, `PostgreSQL 17 + pgvector`, `Dagster`, `MLflow OSS`, `Apache Superset`, `FastAPI`) and `--profile observability` (`Marquez`, `OPA`, `Prometheus`). Remove unwired container theater (such as a standalone `Unity Catalog OSS` sidecar with no active catalog registration path).
- **Why:** Every running container must participate in a real read/write path. `Apache Superset` queries governed Gold exports, `PostgreSQL + pgvector` stores `human_review_queue` and embeddings, `Dagster` orchestrates `2018-2025` partitioned builds, and `Marquez`/`Prometheus` consume live OpenLineage and FastAPI OTLP/metrics traffic.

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

## 7. Honest production-readiness scorecard

| Dimension | Production-grade today | What enterprise multi-tenant scale adds |
|---|---|---|
| **Ingestion & contracts** | SHA-256 manifests, ODCS v3 YAML, Pydantic v2 `SchemaDriftError`, `dlt` incremental merge + DLQ | Managed CDC connectors, Confluent/Glue schema registry |
| **Storage & semantic layer** | Exact `DECIMAL(18,2)` DuckDB, AWAP atomic swaps, `delta-rs` + `compact_and_vacuum()`, `dbt-duckdb` (`61/61` checks, OBT + SCD2 + cumulative) | Cloud object storage (S3/GCS), multi-writer MPP warehouse (Snowflake/ClickHouse/Trino) |
| **Data quality & observability** | 7-rule DQ gate, quarantine DLQ, `meta_dq_runs` SLA enforcement, runtime OpenLineage v2, OTel spans, Prometheus `/metrics`, chaos tests | Managed alerting (PagerDuty/Slack), SLO burn-rate dashboards, distributed tracing collector |
| **Applied ML & AI governance** | Chronological out-of-time ML eval, automated leakage guard, subgroup slices, cost-matrix `tau*`, additive drivers, PSI/KS drift, 3-tier classification, Reverse ETL overrides, full-corpus search eval | Scheduled retraining triggers, shadow model routing, human-reviewer inter-annotator agreement tracking |
| **Security & API** | Typed FastAPI `/api/v1`, RFC 7807 errors, OPA Rego RBAC/masking policies, prompt-injection guard, zero committed secrets | OAuth2/OIDC SSO, API gateway rate limiting and WAF, KMS secret rotation |
