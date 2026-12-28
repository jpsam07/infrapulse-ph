# Design system: InfraPulse PH

This document is the single source of truth for visual design, interaction ergonomics, accessibility, and anti-slop rules for the InfraPulse PH interactive portfolio data app (Phase 5).

## Surface mode and visual world

- **Primary surface mode:** `Operate` (analytical exploration, filtering, anomaly inspection, triage review) paired with `Read` (methodology notes, data-quality definitions, evaluation rubrics).
- **Aesthetic direction:** **Civic-ledger editorial.** Warm paper canvas, crisp white data surfaces, 1px hairline dividers, high-contrast charcoal ink, restrained semantic color strictly reserved for data series and anomaly signals, and disciplined tabular typography.

## Color tokens

Color is a scarce semantic resource. Never use saturated brand colors for large backgrounds or decorative banners.

| Token | Hex | Usage | Contrast vs `#FFFFFF` |
|---|---|---|---|
| `--surface-canvas` | `#F8F7F4` | Page background (warm stone paper) | N/A |
| `--surface-card` | `#FFFFFF` | Primary bento cards, tables, modals | N/A |
| `--surface-subtle` | `#F2F0EC` | Table headers, keyboard chips, hover rows | N/A |
| `--border-hairline` | `#E4E2DC` | All 1px card borders and dividers | N/A |
| `--ink-primary` | `#14171A` | Primary headings, numbers, body copy | `17.9:1` (AAA) |
| `--ink-secondary` | `#4F565E` | Labels, metadata, axis ticks, captions | `7.5:1` (AAA) |
| `--ink-muted` | `#697077` | Secondary helper copy, empty-state hints | `5.0:1` (AA) |
| `--signal-spend` | `#1B5E9E` | Flood-control contract spend series, active nav | `6.7:1` (AA) |
| `--signal-rain` | `#0F766E` | Precipitation and heavy-rain series | `5.4:1` (AA) |
| `--signal-warn-bg` | `#FEF3C7` | Hygiene warning pill fill (PSGC mismatch, missing municipality) | Pair with `--signal-warn-ink` |
| `--signal-warn-ink` | `#92400E` | Warning pill text and border accent | `7.1:1` vs `#FEF3C7` (AAA) |
| `--signal-danger-bg` | `#FEE2E2` | Blocking/cost-outlier pill fill (`cost_exceeds_abc`, quarantine) | Pair with `--signal-danger-ink` |
| `--signal-danger-ink` | `#991B1B` | Danger pill text and outlier markers | `7.3:1` vs `#FEE2E2` (AAA) |
| `--signal-ok-bg` | `#E6F4EA` | Verified/pass status pill fill | Pair with `--signal-ok-ink` |
| `--signal-ok-ink` | `#1E603A` | Pass status text | `6.9:1` vs `#E6F4EA` (AA) |

## Typography tokens

- **Editorial display serif (page titles only):** `'Newsreader', Georgia, serif` with `-0.02em` tracking and `1.15` line-height.
- **UI and body sans-serif:** `'IBM Plex Sans', system-ui, -apple-system, sans-serif` with `1.55` body line-height. Avoid default generic stacks (`Inter`, `Roboto`, `Open Sans`).
- **Monospace (KPIs, PHP amounts, ContractID, SHA-256 hashes, SQL, scores):** `'JetBrains Mono', ui-monospace, SFMono-Regular, monospace` with `font-variant-numeric: tabular-nums`.
- **Type scale:** Page title `28px` (mobile `22px`), section heading `18px`, card title `14px` semibold uppercase-free sentence case, body `14px`, table cell `13px`, micro metadata/pill `11px` uppercase `0.05em` tracking.

## Layout, spacing, and bento grid rules

- **Container width:** `max-w-7xl` (`1280px`) centered with `24px` desktop (`16px` mobile) horizontal gutters.
- **Bento cards:** `background: var(--surface-card)`, `border: 1px solid var(--border-hairline)`, `border-radius: 8px`, internal padding `20px` to `24px`. Zero heavy drop shadows (`shadow-md`, `shadow-lg`, `shadow-xl` are banned).
- **Navigation (Trunk Test compliant):** Persistent top header displaying site identity (`InfraPulse PH`), dataset snapshot date/mode indicator (`Static Gold` or `Live API`), and four top-level tabs with clear active state:
  1. `Overview` (Executive KPIs, regional spend vs rainfall, contractor HHI)
  2. `Projects` (Searchable/filterable 9,855-row explorer, PSGC mismatch & cost-over-ABC views)
  3. `Data Quality` (6-rule DQ gate pass rates, SLA run history, quarantine log, SHA-256 provenance)
  4. `AI Triage Lab` (Confusion matrix, per-class precision/recall, interactive triage & human-review queue)

## Chart and data-table ergonomics

- **Apache ECharts configuration:** Direct-label key values where legible, disable chart junk (no 3D effects, no pie charts for >4 categories, no dual-axis traps without explicit unit badges), use right-aligned `tabular-nums` in tooltips, and include a plain-English takeaway subtitle beneath every chart title.
- **Tables:** Sticky header on scroll, right-aligned numeric columns (`ABC`, `Contract Cost`, `Variance %`, `Confidence`), left-aligned text columns, explicit sort arrows (`aria-sort`), visible row count ("Showing 1 to 25 of 9,855 projects"), and one-click filter reset.
- **Color is never the sole indicator:** Every warning, cost outlier, or mismatch badge pairs color with an explicit text label (`PSGC mismatch`, `Over ABC`, `Review needed`).

## UX heuristics and WCAG 2.2 AA requirements

- **Zero mystery-meat navigation:** Every icon button carries a visible text label or accessible `aria-label` + tooltip; all touch targets are at least `44x44 px`.
- **Keyboard and screen-reader support:** Skip-to-content link as first focusable element, semantic landmarks (`<header>`, `<nav>`, `<main>`, `<footer>`), single `<h1>` per view, logical heading order, visible `2px solid var(--signal-spend)` focus ring (`outline-offset: 2px`), and full keyboard operation for tabs, filters, sort headers, and review drawer actions.
- **Error, loading, and empty states:** Skeleton placeholders during initial JSON/API load, plain-English error banners stating what failed and how to recover (for example, falling back from Live API to Static Gold snapshot), and helpful empty states with a one-click "Reset filters" button.
- **Reduced motion:** Respect `@media (prefers-reduced-motion: reduce)` by disabling transitions and chart entry animations.

## Anti-slop bans

- Zero gradients, neon accents, dark-mode-only cyber themes, or glassmorphism blur cards.
- Zero emojis in UI copy, headings, table cells, or alt text.
- Zero placeholder data ("Acme Builders", "Lorem ipsum", fabricated KPIs). Every rendered number traces back to `data/exports/` or the live FastAPI backend.
- Zero `rounded-full` primary buttons or oversized pill cards (pills reserved strictly for compact status tags).
