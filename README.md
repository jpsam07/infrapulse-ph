<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/repo-banner-dark.svg">
  <img src="docs/assets/brand/repo-banner-light.svg" alt="InfraPulse PH civic-ledger banner summarizing 9,855 validated Philippine flood-control contracts worth PHP 547.60B, 0.9802 macro F1 offline AI evaluation, and a 100 percent free open-source stack.">
</picture>

# InfraPulse PH

**Auditable Philippine flood-control data warehouse, 6-rule data quality gate, evaluated 6-class AI triage pipeline, and dual-theme civic-ledger web application on a 100% free open-source stack.**

InfraPulse PH checks **9,855 real Philippine DPWH flood-control contracts** worth **PHP 547.60 billion** against official PSA geographic codes and Open-Meteo historical rainfall. It catches broken dates, impossible province-region pairs, and over-budget contracts without hiding audit evidence, resolves a `64.5%` generic work-type label wall with evaluated AI + human review, and publishes an interactive public ledger at `$0` hosting cost.

- **New to Philippine flood-control data or data engineering?** Start with [docs/START-HERE.md](docs/START-HERE.md) (plain-English primer tracing one real contract from raw CSV to dashboard).
- **See the real data break and recover step by step:** Open the interactive Marimo EDA story (`uv run marimo run notebooks/01_flood_control_story.py`) or read the zero-setup static page at [web/public/notebooks/flood-control-story.html](web/public/notebooks/flood-control-story.html).
- **System design and interview preparation:** Read [docs/WHY-AND-HOW.md](docs/WHY-AND-HOW.md) (4-rung architectural tradeoffs) and [docs/INTERVIEW-PLAYBOOK.md](docs/INTERVIEW-PLAYBOOK.md) (spoken scripts and 16 tough Q&A drills).
- **Interactive architecture:** Open [end-to-end-dataflow.html](web/public/diagrams/end-to-end-dataflow.html) or [warehouse-erd.html](web/public/diagrams/warehouse-erd.html) locally in any browser (also published with the static web bundle).

## 60-second guided tour

1. **Inspect the data product (30 seconds):** Review the Light and Dark civic-ledger interface below across four views (`Overview`, deterministic faceted `Projects` explorer, `Data Quality` monitor, and `AI Triage Lab` with ISO 4217 currency formatting).
2. **Verify engineering rigor locally (2 minutes):** Run `uv sync && uv run pytest -v && bash tool/check_docs.sh` with zero network access and zero API keys.
3. **Evaluate system-design depth (5 minutes):** Read [docs/WHY-AND-HOW.md](docs/WHY-AND-HOW.md) (WH-questions, compare-and-contrast tradeoffs, honest production scorecard) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (Cloud-to-OSS equivalence across AWS, GCP, and Azure).

## Interactive civic-ledger preview (Light and Dark modes)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/screenshots/overview-dark.png">
  <img src="docs/assets/screenshots/overview-light.png" alt="InfraPulse PH Executive flood-control ledger displaying PHP 547.60B awarded contract cost across 9,855 projects, Region III spending leader, HHI concentration, top 10 regional spend bar chart, and annual rainfall versus regional spend scatter plot.">
</picture>

*Dual-theme WCAG 2.2 AA civic ledger (`Warm Stone Paper` light mode and `Archival Warm Slate` dark mode) with deterministic faceted comboboxes across `Province`, `Contractor`, `ContractID`, and `Description` plus live `PHP` currency formatting in the AI Triage Lab.*

## Verified real-data findings (Milestone 1 snapshot)

- **Scale:** `9,855` flood-control projects (`2018` to `2025`), `2,409` unique contractors, `PHP 547.60B` awarded contract value.
- **Cost-over-ABC (`WARN`):** `770` contracts where awarded `ContractCost` exceeds the Approved Budget for the Contract (`ABC`).
- **Missing municipalities (`INFO`):** `666` contracts with blank or `N/A` municipality values.
- **PSGC region/province mismatches (`WARN`):** `60` contracts whose reported region conflicts with official PSA PSGC province mapping (for example, `24EE0036` reporting Region IV-B / Isabela where PSGC maps Isabela to Region II).
- **Work-type label skew:** `6,352` of `9,855` projects (`64.5%`) carry the catch-all label `Construction of Flood Mitigation Structure`, resolved into 6 structural categories (`0.9802` macro F1 on `150` stratified real projects; `28.67%` escalated for human review).

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagrams/end-to-end-architecture-dark.svg">
  <img src="docs/assets/diagrams/end-to-end-architecture-light.svg" alt="Five-stage open-source data engineering and applied-AI architecture from Philippine public datasets through Pydantic v2 contracts, 6-rule DQ gate, DuckDB medallion and dbt-duckdb models, to Parquet exports, FastAPI, and static React ECharts civic ledger.">
</picture>

Public datasets enter through SHA-256 provenance verification and Pydantic v2 schema-drift contracts, pass a 6-rule DQ gate that isolates blocking defects to quarantine while promoting cleaned records with explicit hygiene flags into DuckDB Silver, feed `dbt-duckdb` Gold marts and 6-class AI evaluation, and export to Parquet, FastAPI `/api/v1`, and static Gold JSON for GitHub Pages.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for **Layer Boundaries** and the **1-to-1 AWS / GCP / Azure Cloud-to-OSS Equivalence Matrix**, or explore the interactive browser diagram at [web/public/diagrams/end-to-end-dataflow.html](web/public/diagrams/end-to-end-dataflow.html).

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

- Plain-English beginner primer (zero prior domain knowledge): [docs/START-HERE.md](docs/START-HERE.md)
- Interactive Marimo EDA and data story: [notebooks/01_flood_control_story.py](notebooks/01_flood_control_story.py) and static HTML [web/public/notebooks/flood-control-story.html](web/public/notebooks/flood-control-story.html)
- System design and 4-rung architectural tradeoffs: [docs/WHY-AND-HOW.md](docs/WHY-AND-HOW.md)
- Spoken interview scripts, translations, and Q&A drills: [docs/INTERVIEW-PLAYBOOK.md](docs/INTERVIEW-PLAYBOOK.md)
- Portfolio case study and positioning playbook: [docs/PORTFOLIO-CASE-STUDY.md](docs/PORTFOLIO-CASE-STUDY.md)
- Brand identity, logo system, and shareability kit: [docs/BRAND.md](docs/BRAND.md)
- Product scope and KPIs: [PRODUCT.md](PRODUCT.md)
- Module boundaries and dependency DAG: [CAPABILITY-MAP.md](CAPABILITY-MAP.md)
- Civic-ledger dual-theme design system and WCAG 2.2 AA rules: [DESIGN.md](DESIGN.md)
- Canonical domain vocabulary: [GLOSSARY.md](GLOSSARY.md)
- Architecture, layer boundaries, and Cloud-to-OSS matrix: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Architecture decision records (`0001` to `0005`): [docs/adr/README.md](docs/adr/README.md)
- Data provenance, star schema, mapping, and dictionary: [docs/DATA.md](docs/DATA.md), [docs/SOURCE_TO_TARGET_MAPPING.md](docs/SOURCE_TO_TARGET_MAPPING.md), [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md)
- Business requirements and ops runbook: [docs/BRD-FRD.md](docs/BRD-FRD.md), [docs/RUNBOOK.md](docs/RUNBOOK.md)
- Evaluation rubric and baseline: [eval/README.md](eval/README.md)
- OpenAPI 3.1 schema: [docs/openapi.json](docs/openapi.json)
- Release history: [CHANGELOG.md](CHANGELOG.md)

## How I used AI

InfraPulse PH was engineered under human architectural leadership with AI coding assistance following a strict gated specification workflow:

- **Human decisions:** Defined the zero-cost OSS guardrail, approved all five ADRs (`dbt-duckdb`, Pydantic v2 contracts + SLA thresholds, 6-class flood taxonomy + 4-trigger human-review escalation, FastAPI `/api/v1` + RFC 7807, and static Gold JSON with dual-theme UX), directed visual architecture and UX corrections, enforced branch promotion (`feat/* -> dev -> main`), and reviewed every phase boundary before committing.
- **AI drafting:** Accelerated boilerplate across DuckDB SQL, dbt models, Pydantic schemas, FastAPI handlers, React/ECharts components, SVG diagrams, and documentation under `AGENTS.md` and `DESIGN.md` constraints.
- **Verification:** Every claim, SQL query, data contract, dbt test, 150-row AI evaluation metric, FastAPI endpoint, Playwright desktop/mobile E2E flow, Archify browser check, and documentation gate was verified locally with deterministic automated checks.
