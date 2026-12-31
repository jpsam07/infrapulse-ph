## Context

Phases 10 through 12 built and verified the full Two-Tier FOSS lakehouse, orchestration, governance, observability, OLTP/pgvector, Hybrid Semantic Search, and Delta-pinned feature store stack (`CAP-11` through `CAP-15`). Existing narrative docs (`README.md`, `docs/ARCHITECTURE.md`) and diagrams (`docs/assets/diagrams/*.svg`, `web/public/diagrams/*.html`) still predate Phases 10 through 12 and do not yet present the complete executive story, FinOps cloud-to-FOSS comparison, or timed demo script. In parallel, `/Users/joaquinsamson/Dev/tech-resources/vault/` acts as the companion Obsidian knowledge base and Tufte `/teach` study hub and needs a clean, public-only sync of the completed InfraPulse PH flagship architecture.

## Goals / Non-Goals

**Goals:**
- Deliver three concise, plain-English executive and demo documents (`docs/EXECUTIVE-BRIEF.md`, `docs/ROSETTA-STONE-FINOPS.md`, `docs/LOOM-WALKTHROUGH.md`) grounded strictly in verified receipts.
- Update the light/dark SVGs in `docs/assets/diagrams/` (`end-to-end-architecture`, `capability-dag`, `cloud-to-oss-equivalence`, `medallion-star-schema`, `dq-and-hitl-flow`, `layer-boundaries`) and interactive Archify HTML views in `web/public/diagrams/` (`end-to-end-dataflow.html`, `warehouse-erd.html`) to depict Phases 10 through 13 accurately with zero Mermaid blocks.
- Sync `.knowledge/` (raw receipt, Phase 13 wiki article, `index.md`, `log.md`) and `/Users/joaquinsamson/Dev/tech-resources/vault/` (FOSS stack matrix cross-links and Tufte `/teach` lesson + cheat sheet) with strict adherence to privacy and style gates.
- Keep `AGENTS.md` + `conductor/tracks.md` + `.knowledge/wiki/index.md` well under 500 lines and keep Tier 1 CI offline and green.

**Non-Goals:**
- Adding new Python runtime dependencies or modifying Tier 1 warehouse/AI logic.
- Running Docker Compose or pushing to `origin` without explicit user approval.
- Copying or referencing any private repository code, metrics, or credentials in either `infrapulse-ph` or `tech-resources`.

## Decisions

### Decision 1: Plain-English executive docs grounded in immutable `.knowledge/raw/` receipts
- **Choice:** Author `docs/EXECUTIVE-BRIEF.md`, `docs/ROSETTA-STONE-FINOPS.md`, and `docs/LOOM-WALKTHROUGH.md` by citing verified outputs from Phases 1 through 12 (`9,855` real DPWH contracts, `0.00` PHP centavo drift, `46/46` dbt checks, `42` offline pytest checks, `0.9802` triage macro F1, `1.0` Hybrid Search `Recall@5`/`MRR`/`NDCG@5`).
- **Rationale:** Prevents metric drift and guarantees every claim survives `tool/check_docs.sh` and technical interview scrutiny.

### Decision 2: Direct SVG regeneration and interactive Archify HTML refresh (zero Mermaid)
- **Choice:** Regenerate the 6 light/dark SVG diagram pairs in `docs/assets/diagrams/` using the existing InfraPulse editorial palette (`DESIGN.md` light `#F8F7F4` and dark `#14171A` surfaces, accessible contrast, `role="img"`, `<title>` and `<desc>`) and refresh the interactive Archify HTML diagrams in `web/public/diagrams/` (`end-to-end-dataflow.html` and `warehouse-erd.html`) to include `dlt`, `delta-rs`/Iceberg, `DECIMAL(18,2)` AWAP/SCD2, Dagster/PySpark, OpenLineage/OPA/OpenTofu, `PostgreSQL + pgvector`, Hybrid Search, and `MLflow OSS`.
- **Rationale:** Keeps visual architecture synchronized with passing code while honoring the zero-Mermaid rule and WCAG 2.2 AA contrast standards.

### Decision 3: Scoped public-only sync into `tech-resources/vault/`
- **Choice:** Add an InfraPulse PH flagship case-study note under `/Users/joaquinsamson/Dev/tech-resources/vault/foss-stacks/stacks/infrapulse-ph-two-tier-lakehouse.md` (linked from `FOSS-STACK-MATRIX.md` if appropriate) and a Tufte-style `/teach` lesson plus quick-reference cheat sheet under `/Users/joaquinsamson/Dev/tech-resources/vault/study/lessons/` and `vault/study/reference/`, referencing only public InfraPulse PH architecture and verified public data receipts.
- **Rationale:** Preserves the hard privacy boundary while turning the completed Phases 10 to 12 engineering work into durable, reusable study and interview-defense material.

## Risks / Trade-offs

- **Startup context line budget (`< 500` lines):** Adding Phase 13 entries to `conductor/tracks.md` and `.knowledge/wiki/index.md` adds ~4 lines (projected `~179/500L`), staying well below the 500-line ceiling enforced by `tool/check_docs.sh`.
- **Diagram SVG legibility:** Adding Phases 10 to 12 components increases node density; mitigate by grouping Tier 1 core vs Tier 2 opt-in bands cleanly with consistent spacing and verifying light/dark readability.
- **Cross-repo edits (`tech-resources`):** Any edits in `/Users/joaquinsamson/Dev/tech-resources` stay clean, additive, and uncommitted unless the user explicitly asks to commit them there.
