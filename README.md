# InfraPulse PH

Open-source Philippine flood-control data warehouse, data quality gate, evaluated applied-AI triage platform, and interactive civic-ledger web application.

Built on a **100% free open-source stack** and **real, publicly licensed Philippine open datasets**, InfraPulse PH ingests `9,855` DPWH flood-control contracts (`PHP 547.60B`), validates locations against official PSA PSGC codes, joins `11,688` Open-Meteo daily rainfall observations, isolates defective rows in quarantine, models Silver/Gold marts with `dbt-duckdb`, evaluates 6-class AI project classification offline, serves a typed FastAPI `/api/v1` API, and publishes a zero-cost static portfolio web app.

## Verified real-data findings (Milestone 1 snapshot)

- **Scale:** `9,855` flood-control projects (`2018` to `2025`), `2,409` unique contractors, `PHP 547.60B` awarded contract value.
- **Cost-over-ABC (`WARN`):** `770` contracts where awarded `ContractCost` exceeds the Approved Budget for the Contract (`ABC`).
- **Missing municipalities (`INFO`):** `666` contracts with blank or `N/A` municipality values.
- **PSGC region/province mismatches (`WARN`):** `60` contracts whose reported region conflicts with official PSA PSGC province mapping (for example, `24EE0036` reporting Region IV-B / Isabela where PSGC maps Isabela to Region II).
- **Work-type label skew:** `6,352` of `9,855` projects (`64.5%`) carry the catch-all label `Construction of Flood Mitigation Structure`, which the Phase 4 evaluated AI classifier resolves into 6 structural categories (`0.9802` macro F1 on `150` stratified real projects; `28.67%` escalated for human review).

## Architecture

```mermaid
flowchart LR
    RAW["Real PH Open Data (BetterGov CSV, PSA PSGC, Open-Meteo)"] --> FETCH["infrapulse fetch (SHA-256 manifest.json)"]
    FETCH --> DQ["Pydantic v2 Schema Drift + 6-Rule DQ Gate + SLA Evaluator"]
    DQ -->|Blocking Errors| QRN["quarantine_projects (Zero Bad Rows in Gold)"]
    DQ -->|Valid Rows + Hygiene Flags| SLV["DuckDB Silver (Idempotent Upsert) + meta_dq_runs"]
    SLV --> DBT["dbt-duckdb (6 Models, 21 Schema & Singular Tests)"]
    SLV --> EXP["infrapulse export-bi (Partitioned Parquet, BI CSVs, Lineage, Gold JSON)"]
    SLV --> API["FastAPI /api/v1 (KPIs, DQ Audit, AI Triage, HITL Review Queue)"]
    EXP --> WEB["Static React + TypeScript + ECharts Civic Ledger (GitHub Pages)"]
```

*Alt text:* Data flows from public Philippine datasets through SHA-256 ingestion, Pydantic schema contracts, and a 6-rule DQ gate that isolates blocking defects to quarantine while promoting cleaned records into DuckDB Silver, feeding dbt-duckdb marts, partitioned Parquet and static Gold JSON exports, a versioned FastAPI service, and a static React and ECharts portfolio app.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the **1-to-1 AWS / GCP / Azure Cloud-to-OSS Equivalence Matrix**.

## Real public data sources and licenses

1. **BetterGov.PH Flood-Control Projects CSV** (`bettergovph/bettergov`, MIT License; public DPWH / `sumbongsapangulo.ph` records)
2. **PSA PSGC Regions and Provinces API** (`psgc.gitlab.io/api`, official Philippine Standard Geographic Code)
3. **Open-Meteo Historical Weather Archive API** (`archive-api.open-meteo.com`, CC BY 4.0)

## Quick start

### 1. Run the offline verification suite (zero API keys, zero network)

```bash
uv sync
uv run ruff check .
uv run mypy src
uv run pytest -v
bash tool/check_docs.sh
bash tool/check_promotion_policy.sh
```

### 2. Run the live public data pipeline, dbt models, and BI exports

```bash
uv run infrapulse fetch
uv run infrapulse build --enforce-sla
uv run dbt build --project-dir dbt --profiles-dir dbt
uv run infrapulse export-bi
uv run infrapulse report
uv run infrapulse eval --check-baseline eval/baseline.json
```

### 3. Run the FastAPI service or Docker container

```bash
uv run uvicorn infrapulse.api:app --host 127.0.0.1 --port 8000
# Or via Docker:
docker compose up --build
```

### 4. Launch the interactive civic-ledger web app

```bash
mkdir -p web/public/data
cp data/exports/web/summary.json data/exports/web/projects.json data/exports/web/dq.json web/public/data/
cp eval/baseline.json web/public/data/eval.json
cp data/exports/lineage_manifest.json web/public/data/lineage.json
cd web && npm install && npm run dev
```

## Documentation index

- Product scope and KPIs: [PRODUCT.md](PRODUCT.md)
- Module boundaries and DAG: [CAPABILITY-MAP.md](CAPABILITY-MAP.md)
- Civic-ledger design system and WCAG 2.2 AA rules: [DESIGN.md](DESIGN.md)
- Canonical domain vocabulary: [GLOSSARY.md](GLOSSARY.md)
- Architecture and Cloud-to-OSS matrix: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Architecture decision records (`0001` to `0005`): [docs/adr/README.md](docs/adr/README.md)
- Data provenance, mapping, and dictionary: [docs/DATA.md](docs/DATA.md), [docs/SOURCE_TO_TARGET_MAPPING.md](docs/SOURCE_TO_TARGET_MAPPING.md), [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md)
- Business requirements and ops runbook: [docs/BRD-FRD.md](docs/BRD-FRD.md), [docs/RUNBOOK.md](docs/RUNBOOK.md)
- Evaluation rubric and baseline: [eval/README.md](eval/README.md)
- OpenAPI 3.1 schema: [docs/openapi.json](docs/openapi.json)
- Release history: [CHANGELOG.md](CHANGELOG.md)

## How I used AI

InfraPulse PH was engineered under human architectural leadership with AI coding assistance following a strict gated specification workflow:

- **Human decisions:** Defined the zero-cost OSS guardrail, approved all five ADRs (`dbt-duckdb`, Pydantic v2 contracts + SLA thresholds, 6-class flood taxonomy + 4-trigger human-review escalation, FastAPI `/api/v1` + RFC 7807, and static Gold JSON on GitHub Pages), enforced branch promotion (`feat/* -> dev -> main`), and reviewed every phase boundary before committing.
- **AI drafting:** Accelerated boilerplate across DuckDB SQL, dbt models, Pydantic schemas, FastAPI handlers, React/ECharts views, and documentation under `AGENTS.md` and `DESIGN.md` constraints.
- **Verification:** Every claim, SQL query, data contract, dbt test, 150-row AI evaluation metric, FastAPI endpoint, Playwright desktop/mobile E2E flow, and documentation gate was verified locally with deterministic automated checks.
