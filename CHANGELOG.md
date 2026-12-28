# Changelog

All notable changes to InfraPulse PH are documented here. Entries are grouped by user impact following Keep a Changelog and Semantic Versioning.

## [1.0.0] - 2026-12-28

### Added
- **Repository harness and Karpathy LLM Wiki:** Added tool-agnostic `AGENTS.md`, thin tool shims (`CLAUDE.md`, `.github/copilot-instructions.md`), `PRODUCT.md`, `CAPABILITY-MAP.md`, `GLOSSARY.md`, `DESIGN.md`, `.knowledge/` grounded wiki, and automated `tool/check_docs.sh` and `tool/check_promotion_policy.sh` gates.
- **Architecture decisions (`docs/adr/0001` to `0005`):** Locked `dbt-duckdb` + GitHub Actions orchestration, Pydantic v2 contracts + partitioned Parquet + DQ SLA gates, 6-class flood-control taxonomy + 4-trigger HITL escalation, FastAPI `/api/v1` + RFC 7807 errors, and static React + ECharts GitHub Pages deployment.
- **Data platform hardening:** Added Pydantic v2 manifest/schema-drift contracts, `meta_pipeline_runs`, `meta_dq_runs`, `quarantine_projects` view, contractor `national_hhi`, column-level `lineage_manifest.json`, `infrapulse export-bi`, and a `dbt-duckdb` project (`6` models, `21` schema and singular tests).
- **Evaluated applied AI and FastAPI `/api/v1`:** Added a stratified 150-row real-project evaluation set (`eval/labeled_projects.jsonl`), zero-key deterministic classifier (`0.9802` macro F1 baseline) + optional Gemini/Ollama/Anthropic adapter, DuckDB-backed `human_review_queue`, versioned FastAPI service with RFC 7807 problem details, and checked-in `docs/openapi.json`.
- **Interactive civic-ledger portfolio app and ops:** Built a static React + TypeScript + Tailwind + Apache ECharts web app (`Overview`, `Projects`, `Data Quality`, `AI Triage Lab`) verified with Playwright desktop and mobile E2E tests, multi-stage `Dockerfile`, `docker-compose.yml`, enterprise docs (`docs/BRD-FRD.md`, `docs/RUNBOOK.md`), and GitHub Actions CI/CD + GitHub Pages deployment workflows.

## [0.1.0] - 2026-12-28

### Added
- **Milestone 1 warehouse baseline:** Live public dataset fetcher with SHA-256 `manifest.json` (`9,855` BetterGov DPWH projects, `17` PSA PSGC regions, `81` provinces, `11,688` Open-Meteo rainfall rows), DuckDB Bronze/Silver/Gold star schema, 6-rule Data Quality Gate with quarantine isolation, and idempotent crash-recovery tests.
