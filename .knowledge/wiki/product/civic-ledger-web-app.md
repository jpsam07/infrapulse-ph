# Civic-ledger web application

> Sources: InfraPulse PH Phase 5 and Phase 6 web implementation and brand verification, 2026-12-28
> Raw: [Phase 5 and Phase 6 civic-ledger web app, branding, and verification](../../raw/product/2026-12-28-phase5-6-civic-ledger-web-and-brand.md)
> Updated: 2026-12-28

## Overview

The InfraPulse PH web app is a static React, TypeScript, Vite, Tailwind CSS, and Apache ECharts interface hosted free on GitHub Pages over compact Gold JSON snapshots (~1.2 MB gzipped). It pairs dual Light/Dark editorial themes with WCAG 2.2 AA accessibility and four focused views.

## Four interactive views

1. **Overview (`OverviewView.tsx`):** Shows four KPI summary cards, a Top 10 regional spend horizontal bar chart, an annual rainfall-vs-spend scatter plot, and a Top 12 contractors table.
2. **Projects (`ProjectsView.tsx`):** Provides deterministic cross-filtered ARIA comboboxes over Province (98), Contractor (2,409), ContractID (9,698), and Description (9,713) with live counts so every selectable option returns matching rows.
3. **Data Quality (`DataQualityView.tsx`):** Displays the latest SLA badge, quarantine/PSGC/over-ABC rates, rule counts, SHA-256 provenance manifest, and an interactive column-level lineage explorer.
4. **AI Triage Lab (`AiTriageView.tsx`):** Displays Macro F1, ECE, escalation rate, a 6x6 confusion matrix heatmap, per-class evaluation metrics, and an interactive triage simulator with live ISO 4217 PHP currency formatting.

## Visual system and verification

- **Themes:** Warm Stone Paper (Light Mode) and Archival Warm Slate (Dark Mode) driven by semantic CSS variables with an anti-FOUC inline script.
- **Accessibility and testing:** WCAG 2.2 AA contrast ratios, skip-to-content link, 44x44 px minimum touch targets, semantic landmarks, and Playwright desktop and mobile E2E coverage (`web/e2e/app.spec.ts`).
- **Diagrams:** Brand-matched Light/Dark custom SVGs in `docs/assets/diagrams/` plus interactive browser explorers (`web/public/diagrams/end-to-end-dataflow.html` and `warehouse-erd.html`).

## See also

- [Accepted architecture decisions and layers](../architecture/accepted-decisions-and-layers.md)
- [AI triage evaluation and FastAPI](../applied-ai/triage-eval-and-api.md)
