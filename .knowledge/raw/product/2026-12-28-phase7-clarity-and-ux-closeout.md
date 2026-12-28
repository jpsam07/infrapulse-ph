# Phase 7 clarity documentation and plain-English web UX closeout

> Source: Local repository web/src/, web/e2e/app.spec.ts, DESIGN.md, docs/START-HERE.md, docs/WHY-AND-HOW.md, docs/INTERVIEW-PLAYBOOK.md, and GLOSSARY.md
> Collected: 2026-12-28
> Published: 2026-12-28

## Plain-English progressive-disclosure web UX (Phase 7)

- Orientation banner (`web/src/components/StartHereBanner.tsx`): Collapsible 60-second beginner guide rendered in `OverviewView.tsx` (`Read 60-second guide` / `Hide 60-second guide`) summarizing ABC legal budget ceilings, PSA PSGC map checks (`24EE0036`), PAGASA 50 mm Yellow Weather Advisory thresholds, and 6-class AI triage + human review, paired with a direct `Open EDA data story` button linking to `./notebooks/flood-control-story.html`.
- Inline accessible term explainers (`web/src/components/TermExplainer.tsx`): Keyboard-accessible `44x44 px` `?` disclosure buttons (`aria-expanded`, `aria-controls`, `role="note"`) added across all 4 KPI cards in `OverviewView.tsx`, `DataQualityView.tsx`, and `AiTriageView.tsx` to define Silver contracts, regional spend share, HHI, ABC and PSGC flags, SLA status, Quarantine, PSGC mismatch, Cost exceeds ABC, Macro F1, ECE, 4-trigger human review, and safe fallback on errors.
- Insight-first copy and navigation: Updated chart subtitles in `OverviewView.tsx` and `AiTriageView.tsx` to state concrete takeaways upfront, added the `24EE0036` trace cue in `ProjectsView.tsx`, and added footer links in `web/src/App.tsx` to `./notebooks/flood-control-story.html` and `./diagrams/end-to-end-dataflow.html`.
- Playwright E2E verification (`web/e2e/app.spec.ts`): Added assertions verifying the `Open EDA data story` link target, toggling `Read 60-second guide` / `Hide 60-second guide`, and opening the `Explain HHI` disclosure panel across `desktop-chrome` (1280x800) and `mobile-chrome` (390x844) with 0 console errors.

## Documentation and harness closeout (v1.2.0)

- Beginner-first documentation suite: `docs/START-HERE.md`, `docs/INTERVIEW-PLAYBOOK.md`, 4-rung `docs/WHY-AND-HOW.md`, and expanded `GLOSSARY.md`.
- Reactive Marimo EDA notebook (`notebooks/01_flood_control_story.py`) and static export (`web/public/notebooks/flood-control-story.html`).
- Mandatory end-of-session `.knowledge/` and `conductor/` maintenance encoded in `AGENTS.md` (99 lines; startup budget under 500 lines).
