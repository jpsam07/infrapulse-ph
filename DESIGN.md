# Design system: InfraPulse PH

This document is the single source of truth for visual design, Light and Dark theme tokens, interaction ergonomics, accessibility, and anti-slop rules for the InfraPulse PH interactive portfolio data app.

## Surface mode and visual world

- **Primary surface mode:** `Operate` (analytical exploration, faceted filtering, anomaly inspection, triage review) paired with `Read` (methodology notes, data-quality definitions, evaluation rubrics).
- **Aesthetic direction:** **Civic-ledger editorial.** Warm stone paper in Light Mode and archival warm slate in Dark Mode, crisp elevated data surfaces, 1px hairline dividers, high-contrast ink, restrained semantic color strictly reserved for data series and anomaly signals, and disciplined tabular typography.

## Color tokens

Color is a scarce semantic resource. Never use saturated brand colors for large backgrounds or decorative banners. Components must reference semantic CSS custom properties (`--surface-*`, `--ink-*`, `--border-*`, `--signal-*`), never hardcoded hex values.

### Light mode (`Warm Stone Paper`)

| Token | Hex | Usage | Contrast vs surface |
|---|---|---|---|
| `--surface-canvas` | `#F8F7F4` | Page background (warm stone paper) | N/A |
| `--surface-card` | `#FFFFFF` | Primary bento cards, tables, popovers | N/A |
| `--surface-subtle` | `#F2F0EC` | Table headers, hover rows, passive chips | N/A |
| `--border-hairline` | `#E4E2DC` | All 1px card borders and dividers | N/A |
| `--ink-primary` | `#14171A` | Primary headings, numbers, body copy | `17.9:1` vs `#FFFFFF` (AAA) |
| `--ink-secondary` | `#4F565E` | Labels, metadata, axis ticks, captions | `7.5:1` vs `#FFFFFF` (AAA) |
| `--ink-muted` | `#697077` | Secondary helper copy, empty-state hints | `5.0:1` vs `#FFFFFF` (AA) |
| `--signal-spend` | `#1B5E9E` | Flood-control contract spend series, focus ring | `6.7:1` vs `#FFFFFF` (AA) |
| `--signal-rain` | `#0F766E` | Precipitation and heavy-rain series | `5.4:1` vs `#FFFFFF` (AA) |
| `--signal-warn-bg` | `#FEF3C7` | Hygiene warning pill fill (PSGC mismatch, missing municipality) | Pair with `--signal-warn-ink` |
| `--signal-warn-ink` | `#92400E` | Warning pill text and border accent | `7.1:1` vs `#FEF3C7` (AAA) |
| `--signal-danger-bg` | `#FEE2E2` | Blocking/cost-outlier pill fill (`cost_exceeds_abc`, quarantine) | Pair with `--signal-danger-ink` |
| `--signal-danger-ink` | `#991B1B` | Danger pill text and outlier markers | `7.3:1` vs `#FEE2E2` (AAA) |
| `--signal-ok-bg` | `#E6F4EA` | Verified/pass status pill fill | Pair with `--signal-ok-ink` |
| `--signal-ok-ink` | `#1E603A` | Pass status text | `6.9:1` vs `#E6F4EA` (AA) |

### Dark mode (`Archival Warm Slate`)

| Token | Hex | Usage | Contrast vs surface |
|---|---|---|---|
| `--surface-canvas` | `#111315` | Page background (warm charcoal slate, avoids pure black halation) | N/A |
| `--surface-card` | `#191C20` | Primary bento cards, tables, popovers | N/A |
| `--surface-subtle` | `#22262B` | Table headers, hover rows, passive chips | N/A |
| `--border-hairline` | `#2E343B` | All 1px card borders and dividers | N/A |
| `--ink-primary` | `#F2F0EC` | Primary headings, numbers, body copy | `15.2:1` vs `#191C20` (AAA) |
| `--ink-secondary` | `#B3B9C1` | Labels, metadata, axis ticks, captions | `8.4:1` vs `#191C20` (AAA) |
| `--ink-muted` | `#8E96A0` | Secondary helper copy, empty-state hints | `5.5:1` vs `#191C20` (AA) |
| `--signal-spend` | `#60A5FA` | Flood-control contract spend series, focus ring | `6.8:1` vs `#191C20` (AA) |
| `--signal-rain` | `#2DD4BF` | Precipitation and heavy-rain series | `9.8:1` vs `#191C20` (AAA) |
| `--signal-warn-bg` | `#3B2A10` | Hygiene warning pill fill | Pair with `--signal-warn-ink` |
| `--signal-warn-ink` | `#FCD34D` | Warning pill text | `9.4:1` vs `#3B2A10` (AAA) |
| `--signal-danger-bg` | `#3B1619` | Blocking/cost-outlier pill fill | Pair with `--signal-danger-ink` |
| `--signal-danger-ink` | `#FCA5A5` | Danger pill text and outlier markers | `8.5:1` vs `#3B1619` (AAA) |
| `--signal-ok-bg` | `#133223` | Verified/pass status pill fill | Pair with `--signal-ok-ink` |
| `--signal-ok-ink` | `#86EFAC` | Pass status text | `9.8:1` vs `#133223` (AAA) |

### Theme switching and persistence

- A `44x44 px` Sun/Moon toggle button sits in the persistent top navigation bar.
- Initialization reads `localStorage` (`infrapulse-theme`), falls back to `window.matchMedia('(prefers-color-scheme: dark)')`, and runs an inline script in `web/index.html` before first paint to prevent Flash of Unstyled Content (`FOUC`).
- Apache ECharts instances subscribe to the active theme and re-render tooltips, axes, split lines, series colors, and heatmap ramps dynamically.

## Typography tokens

- **Editorial display serif (page titles only):** `'Newsreader', Georgia, serif` with `-0.02em` tracking and `1.15` line-height.
- **UI and body sans-serif:** `'IBM Plex Sans', system-ui, -apple-system, sans-serif` with `1.55` body line-height. Avoid default generic stacks (`Inter`, `Roboto`, `Open Sans`).
- **Monospace (KPIs, PHP amounts, ContractID, SHA-256 hashes, SQL, scores):** `'JetBrains Mono', ui-monospace, SFMono-Regular, monospace` with `font-variant-numeric: tabular-nums`.
- **Type scale:** Page title `28px` (mobile `22px`), section heading `18px`, card title `14px` semibold sentence case, body `14px`, table cell `13px`, micro metadata/pill `11px` uppercase `0.05em` tracking.

## Layout, spacing, and bento grid rules

- **Container width:** `max-w-7xl` (`1280px`) centered with `24px` desktop (`16px` mobile) horizontal gutters.
- **Bento cards:** `background: var(--surface-card)`, `border: 1px solid var(--border-hairline)`, `border-radius: 8px`, internal padding `20px` to `24px`. Zero heavy drop shadows (`shadow-md`, `shadow-lg`, `shadow-xl` are banned).
- **Navigation (Trunk Test compliant):** Persistent top header displaying the custom InfraPulse PH SVG logo mark, site identity (`InfraPulse PH`), project count pill (`9,855 completed projects`), six top-level tabs with clear active state, and the Sun/Moon Light/Dark theme toggle:
  1. `Story` (Phased plain-English EDA scrollytelling with sticky ECharts visuals, honest caveats, and deep links into explorer views)
  2. `Overview` (Executive KPIs, normalized `Leaflet` regional choropleth with interval toggle and paired sorted bars, mix-rate inferential callout, regional spend vs rainfall scatter with direct outlier labels)
  3. `Projects` (Deterministic faceted combobox explorer across all 9,855 validated projects)
  4. `Unfinished` (Contracts from the DPWH status source that are not completed: past-due count with its limits beside it, regions, and a filtered list. Loads its file when opened. Never says late or delayed, and never adds its totals to the ledger's, per ADR-0020)
  5. `Data Quality` (7-rule DQ gate pass rates, SLA run history, quarantine log, SHA-256 provenance, column lineage)
  6. `ML & AI Lab` (Classical Tabular ML delay-risk evaluator + additive drivers + drift monitor, 3-tier work-type classification ladder + live ISO 4217 4-trigger simulator, and full-corpus Hybrid Search benchmark)
- **No dev-only controls in public UI:** Never expose local server URL inputs or debug toggles in the public navigation bar.

## Chart, search, and form ergonomics

- **Apache ECharts configuration:** Direct-label key values where legible, disable chart junk (no 3D effects, no pie charts for >4 categories), set explicit axis `nameLocation: 'middle'` and generous `grid` margins (`containLabel: true`) so axis titles never clip on desktop or mobile, use right-aligned `tabular-nums` in tooltips, and include a plain-English takeaway subtitle beneath every chart title.
- **Deterministic faceted search (`Projects`):** Provide accessible ARIA comboboxes (`role="combobox"` + `role="listbox"`) for `Province`, `Contractor`, `ContractID`, and `Description` alongside `Region`, `Year`, and `Anomaly` filters. Cross-filter all options dynamically against active constraints and display live hit counts (`(N)`) next to every option so every selection guarantees matching rows.
- **Currency inputs (`ML & AI Lab`):** Format monetary inputs live as the user types using ISO 4217 notation (`PHP 95,000,000` with comma grouping and up to 2 decimal places, such as `PHP 95,000,000.50`), preserving caret position across edits and paste events.
- **Progressive-disclosure plain-English explainers:** Pair a collapsible 60-second orientation banner (`StartHereBanner`, linking to the interactive Marimo WASM notebook via `NOTEBOOK_URL` in `web/src/config/links.ts`, defaulting to `./notebook/`) with inline `44x44 px` keyboard-accessible `?` disclosure buttons (`TermExplainer`, `aria-expanded` + `role="note"`) next to domain acronyms (`ABC`, `PSGC`, `HHI`, `SLA`, `Macro F1`, `ECE`) so beginners understand every KPI without cluttering the editorial layout.
- **Accessible sticky scrollytelling (`Story`):** Pair a sticky Apache ECharts panel on desktop with scrolling plain-English story chapters tracked via `IntersectionObserver` (stacking cleanly on mobile). Use subtle once-only viewport reveals that disable completely under `@media (prefers-reduced-motion: reduce)`. Never add splash preloaders, scroll hijacking, or content that requires JavaScript animation to become readable.
- **Tables:** Sticky header on scroll, right-aligned numeric columns (`ABC`, `Contract Cost`, `Variance %`, `Confidence`), left-aligned text columns, explicit sort arrows (`aria-sort`), visible row count ("Showing 1 to 25 of 9,855 projects"), and one-click filter reset.
- **Color is never the sole indicator:** Every warning, cost outlier, or mismatch badge pairs color with an explicit text label (`PSGC mismatch`, `Over ABC`, `Review needed`).

## UX heuristics and WCAG 2.2 AA requirements

- **Zero mystery-meat navigation:** Every icon button carries a visible text label or accessible `aria-label` + title tooltip; all interactive touch targets are at least `44x44 px`.
- **Keyboard and screen-reader support:** Skip-to-content link as first focusable element, semantic landmarks (`<header>`, `<nav>`, `<main>`, `<footer>`), single `<h1>` per view, logical heading order, visible `2px solid var(--signal-spend)` focus ring (`outline-offset: 2px`), and full keyboard operation for tabs, comboboxes, sort headers, and theme toggle.
- **Data dates:** Every view shows when the ledger's source was last edited, last checked, and last published. When the last check is more than 14 days old, a warning with `--signal-warn-*` colors and `role="status"` appears below the dates.
- **Source totals:** Never type a total that depends on the source into a page or chart label. Read it from the published files. If an example is written by hand, show the date of its source data.
- **Error, loading, and empty states:** Plain-English error banners stating what failed and how to recover, and helpful empty states with a one-click "Reset filters" button.
- **Reduced motion:** Respect `@media (prefers-reduced-motion: reduce)` by disabling transitions and chart entry animations.

## Anti-slop bans

- Zero gradients, neon cyan/purple accents, dark-mode-only cyber themes, or glassmorphism blur cards.
- Zero emojis in UI copy, headings, table cells, or alt text.
- Zero placeholder data ("Acme Builders", "Lorem ipsum", fabricated KPIs). Every rendered number traces back to `data/exports/` or the live FastAPI backend.
- Zero `rounded-full` primary buttons or oversized pill cards (pills reserved strictly for compact status tags).

## Brand identity and logo assets

The InfraPulse PH mark combines a three-column civic-ledger frame (Bronze, Silver, Gold) intersected by an ascending pulse waveform in Spend Blue and Rainfall Teal. Maintain clear space equal to at least `25%` of mark width on all sides; never apply drop shadows, glows, gradients, or stretched aspect ratios.

| Asset | Path | Purpose |
|---|---|---|
| Standalone mark | `docs/assets/brand/logo-mark.svg` | Header icon, square avatars, small lockups |
| Light / Dark wordmark | `docs/assets/brand/logo-light.svg`, `logo-dark.svg` | Light and Dark documentation lockups |
| README hero banner | `docs/assets/brand/repo-banner-light.svg`, `repo-banner-dark.svg` | GitHub README top banner |
| GitHub social preview | `docs/assets/brand/social-preview.png` | GitHub repository social preview (`1280x640`) |
| Web favicon & OG card | `web/public/favicon.svg`, `web/public/og-image.png` | Browser tabs, bookmarks, link previews (`2400x1260`, shown at `1200x630`) |
