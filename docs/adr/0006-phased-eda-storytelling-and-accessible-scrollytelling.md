# 0006: Adopt a phased EDA storytelling architecture with accessible sticky scrollytelling

Exploratory data analysis (EDA) in InfraPulse PH previously lived only in a separate static HTML notebook page linked from the banner and footer, and it focused on headline sums rather than statistical distributions, missingness audits, and schedule delays. Public reviewers and technical hiring managers need both a deep, verifiable statistical notebook and an in-app guided story that stays plain, fast, and WCAG 2.2 AA accessible.

We will export deterministic EDA statistical receipts to `web/public/data/eda.json` via `infrapulse export-bi`, upgrade `notebooks/01_flood_control_story.py` with full distribution and anomaly coverage, and add a first-class `Story` tab as the opening view in `web/` alongside `Overview`, `Projects`, `Data Quality`, and `AI Triage Lab`. The `Story` view will use lightweight CSS `position: sticky` chart panes, `IntersectionObserver` step tracking, Apache ECharts updates, and gentle once-only viewport reveals that disable completely under `prefers-reduced-motion`. All statistical rigor rules (read-only raw data, coverage and truncation warnings, mean/SD alongside median/IQR/MAD, outlier sensitivity without silent deletion, and non-causal framing) apply everywhere, while real public MIT-licensed DPWH contract IDs remain visible as verifiable civic receipts.

## Considered options

- **GSAP ScrollTrigger plus Lenis smooth-scroll hijacking with a splash preloader:** Delivers agency-style landing motion, but adds bundle weight, overrides native browser scrolling, introduces keyboard and screen-reader hazards, and breaks the calm civic-ledger editorial visual rules in `DESIGN.md`.
- **Keep the EDA story only inside the external Marimo HTML export:** Avoids frontend work, but hides the data narrative behind an off-tab link and prevents direct one-click deep links into filtered `Projects`, `Data Quality`, and `AI Triage Lab` views.
- **Mask all contract IDs and entity names during EDA:** Appropriate for private clinical datasets, but defeats civic audit transparency on public MIT-licensed Philippine government procurement records.

## Consequences

- `src/infrapulse/contracts.py` and `src/infrapulse/export.py` own a typed, offline-tested `eda.json` export contract alongside `summary.json`, `projects.json`, `dq.json`, `eval.json`, and `lineage.json`.
- Both the Marimo notebook and the web `Story` tab read from the same verified DuckDB receipts, guaranteeing zero numeric drift across surfaces.
- `web/` remains zero-dependency for scroll mechanics, respects `prefers-reduced-motion`, and stays verifiable under Playwright E2E and axe WCAG 2.2 AA gates.
