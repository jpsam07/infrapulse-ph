# Civic-ledger web application

> Sources: InfraPulse PH Phases 5 through 9 and Production Overhaul web implementation, geospatial map, ML & AI Lab, and UX verification, 2026-12-28 to 2026-12-31
> Raw: [Phase 5 and Phase 6 civic-ledger web app, branding, and verification](../../raw/product/2026-12-28-phase5-6-civic-ledger-web-and-brand.md), [Phase 7 clarity documentation and plain-English web UX closeout](../../raw/product/2026-12-28-phase7-clarity-and-ux-closeout.md), [Phase 8 Story tab, ADR-0006, and WCAG 2.2 AA verification receipt](../../raw/product/2026-12-29-phase8-story-tab-and-wcag-audit.md), [Phase 9 interactive Marimo html-wasm notebook and ADR-0007 verification receipt](../../raw/product/2026-12-29-phase9-marimo-wasm-notebook.md), [Marimo WASM edit mode, single-source links, Vite dev routing, and legacy redirect verification receipt (v1.4.1)](../../raw/product/2026-12-29-marimo-edit-mode-links-and-redirect.md), [Marimo WASM run --show-code mode and 9 interactive Apache ECharts visuals verification receipt (v1.5.0)](../../raw/product/2026-12-29-marimo-run-show-code-and-interactive-charts.md), [Production lifecycle overhaul verification receipt](../../raw/product/2026-12-31-production-lifecycle-overhaul-verification.md), [Current numbers and data dates receipt](../../raw/product/2027-01-01-current-numbers-and-data-dates.md), [Unfinished view receipt](../../raw/product/2027-01-01-unfinished-view.md), [First impression fixes receipt](../../raw/product/2027-01-02-first-impression-fixes.md)
> Updated: 2027-01-02

## Overview

The InfraPulse PH web app is a static React, TypeScript, Vite, Tailwind CSS, and Apache ECharts interface hosted free on GitHub Pages over compact Gold JSON snapshots (`summary.json`, `eda.json`, `projects.json`, `dq.json`, `eval.json`, and `lineage.json`, ~1.2 MB gzipped). It pairs dual Light/Dark editorial themes with verified WCAG 2.2 AA accessibility across six focused views.

## Six interactive views

1. **Story (`StoryView.tsx`, `storyCharts.ts`):** Opening 6-chapter accessible sticky scrollytelling view driven by `./data/eda.json` (`ADR-0006`). Desktop pairs scrolling plain-English chapters with a sticky Apache ECharts panel synced via `IntersectionObserver`, keyboard focus, and `44x44 px` chapter jump buttons plus interactive sub-view toggles (3 date formats / PSGC mismatches / 366x fan-out; cost brackets / ABC variance; local HHI / Joint Venture vs Solo; full-ledger AI triage / 8-hub rainfall). Mobile stacks inline charts with zero overlapping sticky layers. Each chapter carries inline `TermExplainer` disclosures, a `What this data cannot prove` guardrail, and one-click deep links into `Overview`, pre-filtered `Projects`, `Data Quality`, `ML & AI Lab`, and the interactive Marimo WASM notebook (`./notebook/`).
2. **Overview (`OverviewView.tsx`, `PhilippinesRegionalMap.tsx`):** Shows a collapsible 60-second `StartHereBanner`, four KPI cards with inline `TermExplainer` disclosures, a normalized `Leaflet` (`BSD-2-Clause`) Philippine regional choropleth (`web/public/geo/ph_regions.geojson`) with Quantile/Equal Interval toggle paired with a sorted horizontal bar chart for map-area-bias control, mix-rate inferential callout, Tell-Show-Why chart headlines, and direct scatter outlier labels.
3. **Projects (`ProjectsView.tsx`):** Provides deterministic cross-filtered ARIA comboboxes over Province (98), Contractor (2,409), ContractID (9,698), and Description (9,713) with live counts so every selectable option returns matching rows, supports deep-link presets from `StoryView.tsx`, and cues real trace contracts such as `24EE0036`.
4. **Data Quality (`DataQualityView.tsx`):** Displays the latest SLA badge, quarantine/PSGC/over-ABC rates with inline `TermExplainer` disclosures, rule counts, SHA-256 provenance manifest, and an interactive column-level lineage explorer.
5. **ML & AI Lab (`AiTriageView.tsx`):** Three-panel engineering lab covering (a) Classical Tabular ML Severe Delay Risk (`0.2083` vs `0.0907` PR-AUC with intervals, additive drivers, PSI/KS drift), (b) rule-agreement scores for the 3-Tier Work-Type Classification Ladder (Tier 0 Heuristic, Tier 1 Supervised NLP, Tier 2 LLM Escalation + live ISO 4217 4-trigger simulator), and (c) BM25 search over `9,698` contracts, with dense and hybrid scores shown for comparison.

6. **Unfinished (`UnfinishedView.tsx`):** Shows flood-control contracts that are not completed, from the pinned DPWH status source and apart from the ledger (`ADR-0020`). The count of 4,090 contracts past their original due date stands beside its limits. Its file loads only when the view opens, and a missing file affects no other view. In the navigation it comes after Projects.

## Opening headline and link previews

The Story heading states a finding, with its share read from `eda.json` (39% on the current data). Link preview images use a full web address in `web/index.html`, so a fork must change it.

## Current numbers and data dates

- **Source totals:** Pages, chart labels, and the notebook read them from the published files, and the browser tests read their expected values from the same files. The unchanged tests pass on the full data and on a subset of 3,289 real rows.
- **Data dates:** `DataDates.tsx` shows when the source was last edited, last checked, and last published, and warns when the last check is more than 14 days old. The dates come from `summary.json` and `refresh.json`. The site works without `refresh.json` and shows the dates as unknown.

## Visual system, plain-English UX, and verification

- **Themes:** Warm Stone Paper (Light Mode) and Archival Warm Slate (Dark Mode) driven by semantic CSS variables with an anti-FOUC inline script.
- **Progressive-disclosure explainers and interactive notebook:** All four in-app notebook links share one label (Open interactive Marimo notebook) (`StoryView.tsx`, `StartHereBanner.tsx`, and `App.tsx`) read `NOTEBOOK_URL` from `web/src/config/links.ts` (default `./notebook/`, overridable via `VITE_NOTEBOOK_URL`), pointing to the browser-executed Marimo WASM notebook exported in `--mode run --show-code` with 9 interactive Apache ECharts `6.1.0` visuals (`render_echarts_card()`, built by `uv run infrapulse export-notebook` into gitignored `web/public/notebook/`, `ADR-0007`). `web/vite.config.ts` serves `/notebook/` cleanly during `npm run dev`, and `web/public/notebooks/flood-control-story.html` redirects cached tabs and old bookmarks to `../notebook/`. `TermExplainer.tsx` renders keyboard-accessible `44x44 px` `?` disclosure buttons (`aria-expanded`, `aria-controls`, `role="note"`) across `Story`, `Overview`, `Data Quality`, and `ML & AI Lab`.
- **Accessibility and testing:** WCAG 2.2 AA contrast ratios, skip-to-content link, `44x44 px` minimum touch targets, keyboard-focusable horizontal table regions (`tabIndex={0}` + `role="region"`), `prefers-reduced-motion: reduce` compliance, and `@axe-core/playwright` desktop (`1280x800`) and mobile (`390x844`) E2E coverage (`web/e2e/app.spec.ts`, 20 passed) verifying 0 WCAG 2.2 AA violations across all five views, legacy redirect behavior, 9 mounted ECharts `<canvas>` iframes, and live Pyodide reactivity on two widgets at `/notebook/`.
- **Diagrams:** Brand-matched Light/Dark custom SVGs in `docs/assets/diagrams/` plus interactive browser explorers (`web/public/diagrams/end-to-end-dataflow.html` and `warehouse-erd.html`).

## See also

- [Accepted architecture decisions and layers](../architecture/accepted-decisions-and-layers.md)
- [AI triage evaluation and FastAPI](../applied-ai/triage-eval-and-api.md)
- [Flood-control EDA data story](../eda/flood-control-eda-story.md)
