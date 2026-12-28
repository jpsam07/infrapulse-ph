# Phase 5 and Phase 6 civic-ledger web app, branding, and verification

> Source: Local repository web/src/, DESIGN.md, docs/BRAND.md, and docs/WHY-AND-HOW.md
> Collected: 2026-12-28
> Published: 2026-12-28

## Civic-ledger web application (web/)

- Stack: Static React + TypeScript + Vite + Tailwind CSS + Apache ECharts deployed at $0 on GitHub Pages over compact Gold JSON snapshots (~1.2 MB gzipped).
- Four primary views:
  1. Overview (OverviewView.tsx): 4 KPI cards, Top 10 regional spend horizontal bar chart, Annual rainfall vs regional spend scatter plot, Top 12 contractors table.
  2. Projects (ProjectsView.tsx): Deterministic cross-filtered ARIA comboboxes across Province (98), Contractor (2,409), ContractID (9,698), and Description (9,713) with live match counts so every option guarantees results.
  3. Data Quality (DataQualityView.tsx): Latest SLA badge, quarantine/PSGC/over-ABC rates, DQ rule counts, SHA-256 provenance manifest, and column-level lineage explorer.
  4. AI Triage Lab (AiTriageView.tsx): Macro F1 / ECE / escalation cards, 6x6 confusion matrix heatmap, interactive triage simulator with live ISO 4217 PHP currency inputs, and per-class evaluation table.

## Visual identity, accessibility, and diagrams

- Dual editorial theme system: Warm Stone Paper (Light Mode) and Archival Warm Slate (Dark Mode) using semantic CSS variables and an anti-FOUC inline script.
- Accessibility: WCAG 2.2 AA contrast ratios, skip-to-content link, 44x44 px minimum touch targets, semantic HTML landmarks, and Playwright desktop and mobile E2E coverage (web/e2e/app.spec.ts).
- Visual architecture: Brand-matched custom Light/Dark SVGs under docs/assets/diagrams/ plus interactive HTML diagrams (web/public/diagrams/end-to-end-dataflow.html and warehouse-erd.html).
