# Applied AI evaluation set and labeling rubric

This directory holds the versioned, offline-reproducible evaluation dataset (`labeled_projects.jsonl`) and regression gate baseline (`baseline.json`) for InfraPulse PH project work-type classification (ADR-0003).

## Dataset provenance and stratification

- **Source:** 150 real flood-control projects sampled directly from `silver_flood_projects` (BetterGov.PH DPWH dataset, MIT license).
- **Stratification:** Balanced 25 rows per class across all 6 canonical taxonomy classes (`150` rows total), spread deterministically across Philippine regions and infrastructure years (`2018` to `2025`).
- **Offline CI guarantee:** Committed as a compact JSONL file so `pytest` and `infrapulse eval` run 100% offline with zero API keys or network calls.

## 6-class work-type taxonomy rubric

| Class | Scope definition | Example DPWH signals |
|---|---|---|
| `floodwall_revetment` | Rigid bank-armoring walls and flood barriers | Floodwall, revetment, riverwall, sheet pile, seawall, bank protection |
| `drainage_pumping` | Urban stormwater conveyance and pumping infrastructure | Storm drainage, drainage canal, box culvert (RCBC), outfall, pumping station |
| `slope_protection` | Embankment stabilization and erosion control | Slope protection, gabions, riprap, stone masonry, retaining wall |
| `dredging_desilting` | Channel capacity restoration and waterway clearing | Dredging, desilting, channel excavation, cut-off channel, waterway improvement |
| `dike_levee` | Earthfill or masonry flood containment embankments | Dike, levee, spur dike, sabo dam, embankment |
| `multi_scope_unclear` | Composite works spanning two or more distinct structure classes, or generic titles with insufficient detail | Generic "Construction of Flood Mitigation Structure" without structural detail, or multi-component drainage + revetment packages |

## Human-review escalation policy (ADR-0003)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../docs/assets/diagrams/dq-and-hitl-flow-dark.svg">
  <img src="../docs/assets/diagrams/dq-and-hitl-flow-light.svg" alt="Decision flowchart showing the 6-rule Data Quality Gate routing blocking errors to quarantine and valid rows to Silver, followed by the 6-class AI triage classifier and 4-trigger human-review escalation policy.">
</picture>

Regardless of predicted class, a project routes to `human_review_queue` if any of four triggers fire:

1. Model confidence `< 0.80`
2. `has_psgc_region_mismatch` is true
3. `contract_cost_php > abc_php` (`cost_exceeds_abc`)
4. `contract_cost_php >= 100,000,000` (PHP 100M high-value audit threshold)

## Judge calibration status

The offline baseline evaluator uses deterministic exact-match classification metrics (macro F1, weighted F1, per-class precision/recall, confusion matrix, and confidence calibration ECE) against human-verified gold labels. No LLM-as-a-judge grader is used, so judge calibration is **N/A**.
