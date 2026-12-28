# Phase 8 Story tab, ADR-0006, and WCAG 2.2 AA verification receipt

- Captured: 2026-12-29
- Branch: `feat/phase8-eda-storytelling`
- ADR: `docs/adr/0006-phased-eda-storytelling-and-accessible-scrollytelling.md`

## Verified deliverables

1. **Opening 6-chapter accessible sticky `Story` tab (`web/src/views/StoryView.tsx`, `web/src/views/storyCharts.ts`):**
   - Added `'story'` as the first tab and default landing view in `web/src/App.tsx`, fetching `./data/eda.json` alongside `summary.json`, `projects.json`, `dq.json`, `eval.json`, and `lineage.json`.
   - Desktop (`>= 1024px`) pairs scrolling plain-English chapter cards with a sticky Apache ECharts panel synced via `IntersectionObserver`, keyboard focus, and explicit `44x44 px` chapter jump buttons, plus interactive sub-view toggles (Ch 2: 3 date formats / PSGC mismatches / 366x join fan-out; Ch 3: Cost brackets / ABC variance; Ch 5: Local province HHI / Joint Venture vs Solo; Ch 6: Full-ledger AI triage / 8-hub Rain vs Spend) and a polite `aria-live` chart status announcer.
   - Mobile (`< 1024px`) renders inline chapter charts cleanly with zero sticky overlays.
   - All 6 chapters include inline `44x44 px` `TermExplainer` disclosures (`Coverage bias`, `Static Gold snapshot`, `PSGC`, `Join fan-out`, `ABC`, `Median`, `IQR`, `Schedule variance`, `Local HHI`, `Joint venture`, `PAGASA >= 50 mm`, `Macro F1`, `ECE`), a dedicated `What this data cannot prove` callout, and one-click deep links into `Overview`, pre-filtered `Projects` (`Over ABC`, `24EE0036`, `23FA0034`, `18EB0118`, `ABRA`, `MUNTINLUPA CITY`), `Data Quality`, `AI Triage Lab`, and `./notebooks/flood-control-story.html`.
   - Respects `@media (prefers-reduced-motion: reduce)` with zero scroll hijacking, zero splash preloaders, and `opacity: 1` immediate readability on every chapter card.
2. **Keyboard accessibility & deployment sync:**
   - Added `tabIndex={0}`, `role="region"`, and descriptive `aria-label` attributes to all five horizontally scrollable table containers across `OverviewView.tsx`, `ProjectsView.tsx`, `DataQualityView.tsx`, and `AiTriageView.tsx`.
   - Updated `.github/workflows/deploy-pages.yml` and `docs/RUNBOOK.md` to copy `data/exports/web/eda.json` into `web/public/data/`.
3. **Downstream docs & walkthrough brief:**
   - Synchronized `docs/START-HERE.md`, `docs/WHY-AND-HOW.md`, `docs/INTERVIEW-PLAYBOOK.md`, `docs/PORTFOLIO-CASE-STUDY.md` (adding a compact 5-beat portfolio walkthrough script), `CAPABILITY-MAP.md`, `README.md`, and `CHANGELOG.md` (`v1.3.0`).

## Observed verification outputs

- `cd web && npm run build`: PASSED (`tsc -b && vite build`, 0 errors)
- `cd web && npx playwright test`: PASSED (`4 passed` across `desktop-chrome` 1280x800 and `mobile-chrome` 390x844, verifying Story tab, chapter sync, deep links, all 5 views, Light/Dark theme persistence, `prefers-reduced-motion: reduce`, 0 console errors, and 0 `@axe-core/playwright` WCAG 2.2 AA violations across Story Light/Dark, Overview, Projects, Data Quality, and AI Triage Lab)
- `uv run ruff check .`: PASSED (`All checks passed!`)
- `uv run pytest -v`: PASSED (`13 passed`)
- `bash tool/check_docs.sh`: PASSED
- `bash tool/check_promotion_policy.sh`: PASSED
