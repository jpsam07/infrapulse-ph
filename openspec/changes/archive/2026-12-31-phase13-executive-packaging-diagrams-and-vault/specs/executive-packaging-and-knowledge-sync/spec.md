# executive-packaging-and-knowledge-sync Specification

## Purpose
Deliver stakeholder-ready executive documentation, Cloud-to-FOSS Rosetta Stone and FinOps TCO analysis, a timed 3-minute walkthrough script, updated interactive Archify HTML and light/dark SVG diagrams reflecting Phases 10 through 12 (`CAP-11` to `CAP-16`), and synchronized `.knowledge/` and `tech-resources` Obsidian/Tufte study materials while preserving all offline Tier 1 gates and privacy boundaries.

## ADDED Requirements

### Requirement: Executive brief grounded in verified project receipts
The system SHALL provide `docs/EXECUTIVE-BRIEF.md` summarizing the problem, Two-Tier 100% FOSS architecture, verified warehouse and AI evaluation metrics, and governance posture in a concise executive format backed exclusively by verified `.knowledge/raw/` receipts and passing code.

#### Scenario: Executive brief cites only verified metrics and passes doc checks
- **WHEN** `bash tool/check_docs.sh` validates `docs/EXECUTIVE-BRIEF.md`
- **THEN** all relative links resolve, zero banned phrases or dashes appear, and every quantitative figure (contract count, centavo reconciliation, dbt test count, triage macro F1, Hybrid Search `Recall@5`/`MRR`/`NDCG@5`, and Tier 1 cost) matches verified codebase and `.knowledge/raw/` receipts

### Requirement: Cloud-to-FOSS Rosetta Stone and FinOps TCO comparison
The system SHALL provide `docs/ROSETTA-STONE-FINOPS.md` mapping enterprise cloud data and AI platforms (Databricks, Snowflake, AWS, and GCP) to InfraPulse PH's Two-Tier 100% FOSS equivalents (Tier 1 embedded core and Tier 2 Docker Compose lakehouse and governance profiles) alongside a transparent monthly FinOps TCO breakdown.

#### Scenario: Rosetta Stone maps every architectural layer with explicit Tier 1 and Tier 2 equivalents
- **WHEN** a reader inspects `docs/ROSETTA-STONE-FINOPS.md`
- **THEN** every layer from ingestion and lakehouse storage through orchestration, governance, OLTP/vector search, ML tracking, observability, and static BI delivery maps to concrete OSI-approved FOSS components with explicit trade-offs and `$0` Tier 1 vs local Tier 2 vs managed cloud cost assumptions

### Requirement: Timed 3-minute walkthrough script
The system SHALL provide `docs/LOOM-WALKTHROUGH.md` containing a structured 3-minute presenter walkthrough (`0:00` to `3:00`) with timeboxed segments, exact screen/visual cues, and copy-pasteable Tier 1 and Tier 2 verification commands.

#### Scenario: Walkthrough script commands match live CLI and Makefile entrypoints
- **WHEN** a presenter follows `docs/LOOM-WALKTHROUGH.md`
- **THEN** every referenced CLI command, `Makefile` target, API route, and static web app tab exists in the current repository and executes cleanly without paid API keys

### Requirement: Updated Archify HTML and light/dark SVG architecture diagrams with zero Mermaid
The system SHALL regenerate light/dark SVG diagrams under `docs/assets/diagrams/` and interactive Archify HTML diagrams under `web/public/diagrams/` to reflect the Phase 10 through 13 Two-Tier architecture (`CAP-01` to `CAP-16`, `delta-rs`/Iceberg, Dagster/PySpark, OpenLineage/OPA/OpenTofu, `PostgreSQL + pgvector`, Hybrid Search, and MLflow OSS), and MUST contain zero Mermaid fenced code blocks in repository Markdown files.

#### Scenario: Architecture diagrams render cleanly in light and dark themes with zero Mermaid blocks
- **WHEN** repository Markdown files and `docs/assets/diagrams/` are inspected
- **THEN** updated light/dark SVGs and interactive Archify HTML files include `CAP-11` through `CAP-16` components, maintain accessible titles/descriptions and readable contrast, and zero ```` ```mermaid ```` blocks exist in `docs/`, `README.md`, or `CAPABILITY-MAP.md`

### Requirement: Synchronized project memory and tech-resources Obsidian/Tufte study vault
The system SHALL update `.knowledge/raw/`, `.knowledge/wiki/`, `.knowledge/wiki/index.md`, `.knowledge/wiki/log.md`, `CAPABILITY-MAP.md`, and `conductor/tracks.md`, and SHALL synchronize public-only InfraPulse PH architectural notes and Tufte `/teach` lessons/cheat sheets into `/Users/joaquinsamson/Dev/tech-resources/vault/` without leaking private repository data or exceeding the 500-line startup budget.

#### Scenario: Knowledge integrity, evidence checks, and startup budget pass after sync
- **WHEN** `bash tool/check_docs.sh`, `bash tool/check_promotion_policy.sh`, `openspec validate --all --strict`, `uv run pytest -v`, and `check_evidence.py .knowledge` run
- **THEN** all checks exit `0`, startup context (`AGENTS.md` + `conductor/tracks.md` + `.knowledge/wiki/index.md`) remains strictly under 500 lines, and `tech-resources/vault/` contains synced public-only InfraPulse PH study notes and Tufte lessons
