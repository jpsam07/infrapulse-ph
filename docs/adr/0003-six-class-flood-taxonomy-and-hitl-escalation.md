# 0003: Adopt a 6-class flood-control taxonomy, 150-row real eval set, and 4-trigger human-review escalation

In the Milestone 1 live snapshot, 6,352 of 9,855 projects (64.45%) carry the catch-all DPWH label `Construction of Flood Mitigation Structure`, obscuring what physical infrastructure was actually funded.

We will classify projects from `project_description` and `type_of_work` into a canonical 6-class **Work-type taxonomy**:

1. `floodwall_revetment`: floodwalls, concrete revetments, sheet piles, riverwalls.
2. `drainage_pumping`: storm drainage, canals, culverts, pumping stations, outfalls.
3. `slope_protection`: slope protection, gabions, retaining walls, riprap.
4. `dredging_desilting`: dredging, desilting, channel clearing, river widening.
5. `dike_levee`: dikes, levees, embankments, earthfill barriers, sabo dams.
6. `multi_scope_unclear`: composite works spanning multiple categories or genuinely ambiguous titles.

Evaluation uses a stratified 150-row real-project dataset (`eval/labeled_projects.jsonl`) sampled from `silver_flood_projects` with a written labeling rubric (`eval/README.md`). Classification supports two modes: a deterministic zero-key offline baseline (calibrated keyword/regex and statistical scorer so CI runs offline with zero API keys) and an optional pluggable LLM adapter (`GEMINI_API_KEY`, `OLLAMA_HOST`, or `ANTHROPIC_API_KEY`).

## Human-review escalation triggers

A triaged project routes automatically to `human_review_queue` if any of four conditions holds:

1. Model confidence `< 0.80`.
2. `has_psgc_region_mismatch` is true.
3. `cost_exceeds_abc` is true.
4. `contract_cost_php >= 100,000,000` (PHP 100M high-value audit threshold).

## Considered options

- **Using raw DPWH `TypeofWork` labels as-is:** Leaves 64.45% of projects in one generic bucket and provides no reusable applied-AI evaluation signal.
- **LLM-only classifier requiring API keys:** Breaks offline reproducibility and violates the 100% free zero-key CI guardrail.

## Consequences

- Every release checks macro F1, weighted F1, per-class precision/recall, and confusion matrices against `eval/baseline.json` in `pytest` without network calls.
- High-stakes financial and geographic anomalies always receive human review regardless of classifier confidence.
