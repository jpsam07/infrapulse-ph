# Civic-ledger web application

> Sources: InfraPulse PH Phases 5 through 9 web implementation, brand, WASM notebook, and UX verification, 2026-12-28 to 2026-12-29
> Raw: [Phase 5 and Phase 6 civic-ledger web app, branding, and verification](../../raw/product/2026-12-28-phase5-6-civic-ledger-web-and-brand.md), [Phase 7 clarity documentation and plain-English web UX closeout](../../raw/product/2026-12-28-phase7-clarity-and-ux-closeout.md), [Phase 8 Story tab, ADR-0006, and WCAG 2.2 AA verification receipt](../../raw/product/2026-12-29-phase8-story-tab-and-wcag-audit.md), [Phase 9 interactive Marimo html-wasm notebook and ADR-0007 verification receipt](../../raw/product/2026-12-29-phase9-marimo-wasm-notebook.md), [Marimo WASM edit mode, single-source links, Vite dev routing, and legacy redirect verification receipt (v1.4.1)](../../raw/product/2026-12-29-marimo-edit-mode-links-and-redirect.md), [Marimo WASM run --show-code mode and 9 interactive Apache ECharts visuals verification receipt (v1.5.0)](../../raw/product/2026-12-29-marimo-run-show-code-and-interactive-charts.md)
> Updated: 2026-12-29

## Overview

The InfraPulse PH web app is a static React, TypeScript, Vite, Tailwind CSS, and Apache ECharts interface hosted free on GitHub Pages over compact Gold JSON snapshots (`summary.json`, `eda.json`, `projects.json`, `dq.json`, `eval.json`, and `lineage.json`, ~1.2 MB gzipped). It pairs dual Light/Dark editorial themes with verified WCAG 2.2 AA accessibility across five focused views.

## Five interactive views

1. **Story (`StoryView.tsx`, `storyCharts.ts`):** Opening 6-chapter accessible sticky scrollytelling view driven by `./data/eda.json` (`ADR-0006`). Desktop pairs scrolling plain-English chapters with a sticky Apache ECharts panel synced via `IntersectionObserver`, keyboard focus, and `44x44 px` chapter jump buttons plus interactive sub-view toggles (3 date formats / PSGC mismatches / 366x fan-out; cost brackets / ABC variance; local HHI / Joint Venture vs Solo; full-ledger AI triage / 8-hub rainfall). Mobile stacks inline charts with zero overlapping sticky layers. Each chapter carries inline `TermExplainer` disclosures, a `What this data cannot prove` guardrail, and one-click deep links into `Overview`, pre-filtered `Projects`, `Data Quality`, `AI Triage Lab`, and the interactive Marimo WASM notebook (`./notebook/`).
2. **Overview (`OverviewView.tsx`):** Shows a collapsible 60-second `StartHereBanner` (with a direct link to `./notebook/`), four KPI summary cards with inline `TermExplainer` disclosure buttons, a Top 10 regional spend horizontal bar chart, an annual rainfall-vs-spend scatter plot, and a Top 12 contractors table.
3. **Projects (`ProjectsView.tsx`):** Provides deterministic cross-filtered ARIA comboboxes over Province (98), Contractor (2,409), ContractID (9,698), and Description (9,713) with live counts so every selectable option returns matching rows, supports deep-link presets from `StoryView.tsx`, and cues real trace contracts such as `24EE0036`.
4. **Data Quality (`DataQualityView.tsx`):** Displays the latest SLA badge, quarantine/PSGC/over-ABC rates with inline `TermExplainer` disclosures, rule counts, SHA-256 provenance manifest, and an interactive column-level lineage explorer.
5. **AI Triage Lab (`AiTriageView.tsx`):** Displays Macro F1, ECE, escalation rate, and misclassified slice counts with inline `TermExplainer` disclosures, a 6x6 confusion matrix heatmap, per-class evaluation metrics, and an interactive triage simulator with live ISO 4217 PHP currency formatting.

## Visual system, plain-English UX, and verification

- **Themes:** Warm Stone Paper (Light Mode) and Archival Warm Slate (Dark Mode) driven by semantic CSS variables with an anti-FOUC inline script.
- **Progressive-disclosure explainers and interactive notebook:** All four in-app notebook links (`StoryView.tsx`, `StartHereBanner.tsx`, and `App.tsx`) read `NOTEBOOK_URL` from `web/src/config/links.ts` (default `./notebook/`, overridable via `VITE_NOTEBOOK_URL`), pointing to the browser-executed Marimo WASM notebook exported in `--mode run --show-code` with 9 interactive Apache ECharts `5.6.0` visuals (`render_echarts_card()`, built by `uv run infrapulse export-notebook` into gitignored `web/public/notebook/`, `ADR-0007`). `web/vite.config.ts` serves `/notebook/` cleanly during `npm run dev`, and `web/public/notebooks/flood-control-story.html` redirects cached tabs and old bookmarks to `../notebook/`. `TermExplainer.tsx` renders keyboard-accessible `44x44 px` `?` disclosure buttons (`aria-expanded`, `aria-controls`, `role="note"`) across `Story`, `Overview`, `Data Quality`, and `AI Triage Lab`.
- **Accessibility and testing:** WCAG 2.2 AA contrast ratios, skip-to-content link, `44x44 px` minimum touch targets, keyboard-focusable horizontal table regions (`tabIndex={0}` + `role="region"`), `prefers-reduced-motion: reduce` compliance, and `@axe-core/playwright` desktop (`1280x800`) and mobile (`390x844`) E2E coverage (`web/e2e/app.spec.ts`, 8 passed) verifying 0 WCAG 2.2 AA violations across all five views, legacy redirect behavior, 9 mounted ECharts `<canvas>` iframes, and live Pyodide reactivity on two widgets at `/notebook/`.
- **Diagrams:** Brand-matched Light/Dark custom SVGs in `docs/assets/diagrams/` plus interactive browser explorers (`web/public/diagrams/end-to-end-dataflow.html` and `warehouse-erd.html`).

## See also

- [Accepted architecture decisions and layers](../architecture/accepted-decisions-and-layers.md)
- [AI triage evaluation and FastAPI](../applied-ai/triage-eval-and-api.md)
- [Flood-control EDA data story](../eda/flood-control-eda-story.md)
