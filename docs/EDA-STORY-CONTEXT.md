# InfraPulse PH: Phased EDA and data storytelling

## Users

- **Everyday citizens, students, and journalists:** Read on laptops or phones with zero background in Philippine public works or SQL. They need plain English, immediate definitions of acronyms (`ABC`, `PSGC`, `HHI`, `Median`), honest explanations of what numbers do not prove, and verifiable links to real public contract IDs.
- **Data engineers, analytics engineers, and applied AI reviewers:** Inspect statistical rigor, distribution skew, join grain safety, missingness across raw columns, offline reproducibility, and how AI errors are caught before reaching charts.
- **Hiring managers and staff reviewers:** Scan the opening story in 2 to 3 minutes to judge clarity, engineering judgment, and product polish, then click directly into the underlying explorer tables, lineage proofs, or Marimo notebook.

## Product

InfraPulse PH is a 100% free, open-source civic data platform built on three public datasets (`9,855` BetterGov.PH DPWH flood-control contracts worth `PHP 547.60B`, PSA PSGC official geography, and Open-Meteo daily rainfall across 8 hubs). The static React + TypeScript + ECharts web app deploys free on GitHub Pages alongside a browser-executed pure-Python Marimo `html-wasm` EDA notebook ([notebooks/01_flood_control_story.py](../notebooks/01_flood_control_story.py), live at [https://jpsam07.github.io/infrapulse-ph/notebook/](https://jpsam07.github.io/infrapulse-ph/notebook/)). Both surfaces read the same verified Gold JSON receipts (`eda.json`, `summary.json`, `eval.json`).

## Constraints

- **Zero paid services:** Every pipeline step, test, notebook export, and web deploy must run with free open-source tools and zero API keys in CI.
- **Design and accessibility:** Follow [DESIGN.md](../DESIGN.md) Light (`Warm Stone Paper`) and Dark (`Archival Warm Slate`) tokens, 1px hairline cards, `44x44 px` touch targets, WCAG 2.2 AA contrast, keyboard navigation, and `prefers-reduced-motion`. Zero splash preloaders, zero scroll hijacking, zero gradients, and zero emojis.
- **Simplified English everywhere:** Use clear, everyday words without sacrificing technical accuracy or hiding formulas, sample sizes, or caveats.
- **Single source of truth:** Every rendered statistic traces to `data/warehouse/infrapulse.duckdb`, `data/exports/web/eda.json`, and immutable evidence snapshots in `.knowledge/raw/eda/`.

## Ethical stance

- **Audit signals, never legal accusations:** Frame `ContractCost > ABC`, PSGC mismatches, late completions, and local contractor concentration as verifiable data anomalies and policy questions, never as legal proof of corruption.
- **Evidence before emotion:** Apply five strict storytelling refusals: never smooth messy data into a clean fake arc, never invent tension to fit a pre-chosen feature, never use narrative appeal in place of statistical proof, never force a hero's journey onto steady or multi-path data, and never hide partial-year coverage limits (`2018-2020`, `2025`).
- **Transparent AI boundaries:** State classifier error counts, calibration error (`ECE`), and the four human-review triggers plainly wherever AI categories appear.
- **Accessible by default:** Every animated scroll reveal degrades cleanly to static, readable content when JavaScript or motion is disabled.

## Success

A first-time reader with no Philippine procurement or data background can scroll through the phased story in under 5 minutes, explain in plain words where raw public flood-control spreadsheets break, how spending, delays, and rainfall actually behave, and what limits the data carries, then jump straight into any filtered table or Marimo cell to verify every number themselves.

## Open questions

None. All Round 1 alignment choices are recorded in [ADR-0006](adr/0006-phased-eda-storytelling-and-accessible-scrollytelling.md).
