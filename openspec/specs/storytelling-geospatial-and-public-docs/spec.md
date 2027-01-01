# storytelling-geospatial-and-public-docs Specification

## Purpose
Upgrade the web application and Marimo WASM notebook with conclusion-first BI storytelling, a normalized Philippine geospatial map with spatial-bias controls, and a 3-panel `ML & AI Lab`; clean private career-prep docs out of the public repository; rebuild public documentation under Diataxis with custom diagrams and fresh screenshots; and synchronize project memory and external study materials.

## Requirements

### Requirement: Conclusion-first visual storytelling and normalized Philippine geospatial map
The system SHALL apply conclusion-first "Tell, show, why" chart titles, direct outlier annotations, zero baselines, visible snapshot freshness timestamps, and correlation-vs-causation badges across `web/src/views/*`, and SHALL render a normalized Philippine regional map using `Leaflet` (`BSD-2-Clause`) and static `web/public/data/ph_regions.geojson` paired with a sorted horizontal bar chart and an explicit interval classification toggle.

#### Scenario: Geospatial view renders normalized regional map with area-bias control
- **WHEN** a user opens the Overview view in the static React web app in Light or Dark mode
- **THEN** the `Leaflet` regional map renders normalized rates (such as spend per project, over-ABC rate, or delay rate) alongside a synchronized sorted horizontal bar chart and interval toggle, with zero `@axe-core/playwright` WCAG 2.2 AA violations

### Requirement: Unified ML & AI Lab and synchronized Marimo WASM notebook
The system SHALL upgrade `AiTriageView.tsx` into `ML & AI Lab` presenting three distinct panels (Classical Tabular ML delay risk with SHAP drivers and drift monitor, 3-Tier Work-Type Classification ladder with live 4-trigger HITL simulator, and Full-Corpus Hybrid Search), and SHALL synchronize `notebooks/01_flood_control_story.py` and the static `/notebook/` Marimo WASM export with the new statistical and ML receipts.

#### Scenario: Web app and Marimo WASM notebook pass build and Playwright verification
- **WHEN** `uv run infrapulse export-notebook` and `cd web && npm run build && npx playwright test` execute offline
- **THEN** desktop and mobile views across `Story`, `Overview + Map`, `Projects + Hybrid Search`, `Data Quality`, `ML & AI Lab`, and `/notebook/` render cleanly with zero console errors and zero WCAG 2.2 AA violations

### Requirement: Clean Diataxis public documentation
The system SHALL remove private job-search and redundant docs from public `docs/` (after backing up personal prep notes outside the repo) and maintain a Diataxis public documentation suite (`README.md`, `docs/GETTING-STARTED.md`, `docs/ARCHITECTURE.md`, `docs/DESIGN-TRADEOFFS.md`, `docs/METHODOLOGY.md`, `docs/FINDINGS.md`) free of delivery-phase narration and AI filler prose.

#### Scenario: Documentation and evidence gates pass cleanly
- **WHEN** `bash tool/check_docs.sh`, `openspec validate --all --strict`, and `check_evidence.py .knowledge` run after documentation and `.knowledge/` sync
- **THEN** all checks exit `0`, startup context (`AGENTS.md` + `conductor/tracks.md` + `.knowledge/wiki/index.md`) remains strictly under 500 lines, and zero broken links or banned prose patterns exist

### Requirement: Custom diagrams and fresh screenshots
The system SHALL regenerate custom Light/Dark SVGs and interactive Archify HTML diagrams (zero Mermaid), and capture fresh Light/Dark Playwright screenshots.

#### Scenario: Visuals cover both themes
- **WHEN** a reader opens the public documentation
- **THEN** each custom SVG diagram and each screenshot has a Light and a Dark version, and no Mermaid block exists
