## 1. Executive documentation and demo script (`CAP-16`)

- [x] 1.1 Author `docs/EXECUTIVE-BRIEF.md` (1-page executive narrative with verified Phase 1 to 12 receipts, Two-Tier architecture summary, and governance posture).
- [x] 1.2 Author `docs/ROSETTA-STONE-FINOPS.md` (Cloud-to-FOSS Rosetta Stone mapping Databricks/Snowflake/AWS/GCP to InfraPulse PH Tier 1 and Tier 2 components plus transparent monthly FinOps TCO table).
- [x] 1.3 Author `docs/LOOM-WALKTHROUGH.md` (timed `0:00` to `3:00` presenter walkthrough script with visual cues and copy-pasteable Tier 1 and Tier 2 commands).
- [x] 1.4 Update `README.md` and `docs/ARCHITECTURE.md` to link the new executive docs and reflect the Two-Tier lakehouse, governance, and applied-AI architecture.

## 2. Architecture diagrams (zero Mermaid)

- [x] 2.1 Regenerate light and dark SVGs under `docs/assets/diagrams/` (`end-to-end-architecture`, `capability-dag`, `cloud-to-oss-equivalence`, `medallion-star-schema`, `dq-and-hitl-flow`, `layer-boundaries`) reflecting `CAP-01` through `CAP-16`.
- [x] 2.2 Regenerate interactive Archify HTML diagrams under `web/public/diagrams/` (`end-to-end-dataflow.html` and `warehouse-erd.html`) reflecting Phases 10 to 12 (Delta/Iceberg, SCD2/cumulative marts, Dagster/PySpark, OpenLineage/OPA/OpenTofu, `PostgreSQL + pgvector`, Hybrid Search, MLflow OSS).
- [x] 2.3 Verify zero Mermaid blocks across repository Markdown files and confirm `cd web && npm run build` stays green.

## 3. Knowledge base and `tech-resources` Obsidian/Tufte sync

- [x] 3.1 Sync public-only InfraPulse PH Two-Tier stack note and Tufte `/teach` lesson and cheat sheet into `/Users/joaquinsamson/Dev/tech-resources/vault/` (respecting hard privacy boundaries).
- [x] 3.2 Add immutable raw evidence receipt under `.knowledge/raw/product/` and compiled Phase 13 wiki article under `.knowledge/wiki/product/`, updating `.knowledge/wiki/index.md` and `.knowledge/wiki/log.md`.
- [x] 3.3 Update `CAPABILITY-MAP.md` (`CAP-16` -> `Verified (Phase 13)`) and `conductor/tracks.md` (add checked Phase 13 entry).

## 4. Verification and approval gates

- [x] 4.1 Run full Tier 1 verification suite:
  - `uv run ruff check .`
  - `uv run pytest -v`
  - `cd web && npm run build`
  - `bash tool/check_docs.sh`
  - `bash tool/check_promotion_policy.sh`
  - `openspec validate --all --strict`
  - `python3 "$HOME/.agents/skills/karpathy-llm-wiki/scripts/check_evidence.py" .knowledge`
- [x] 4.2 Present verified Phase 13 summary and pause for explicit user approval before `openspec archive`, `git commit`, `git merge` into `dev`, or any `git push`.
