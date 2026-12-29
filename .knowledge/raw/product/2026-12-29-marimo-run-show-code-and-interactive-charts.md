# Marimo WASM run --show-code mode and 9 interactive Apache ECharts visuals verification receipt (v1.5.0)

- Captured: 2026-12-29
- Branch: `feat/marimo-run-show-code-interactive-charts`
- ADR: `docs/adr/0007-interactive-marimo-wasm-notebook-architecture.md` (Amendment 2026-12-29, v1.5.0)

## Verified deliverables

1. **Default Marimo WASM export switched to `--mode run --show-code` (`src/infrapulse/notebook_export.py`):**
   - Set `DEFAULT_EXPORT_MODE = "run"` and `DEFAULT_SHOW_CODE = True` so `uv run infrapulse export-notebook` executes `marimo -y export html-wasm --mode run --show-code --no-sandbox`.
   - Moved the 65 KB embedded-JSON bootstrap cell (`embedded_eda_json`, `embedded_summary_json`, `embedded_eval_json`) to the bottom of `notebooks/01_flood_control_story.py` so opening `/notebook/` shows the title, KPIs, clean analysis code, and interactive charts first.
2. **9 interactive Apache ECharts visuals in pure Python (`notebooks/01_flood_control_story.py`):**
   - Added a reusable `render_echarts_card()` helper using `mo.iframe(...).style(...)` and Apache ECharts `5.6.0` (`https://cdn.jsdelivr.net/npm/echarts@5.6.0/dist/echarts.min.js`) with zero extra Python dependencies, `ResizeObserver` responsive sizing, `tooltip.confine: true`, `renderMode: "richText"`, Save-as-PNG toolbox (`pixelRatio: 2`), and offline fallback notice.
   - Replaced all 9 static SVG charts across Chapters 1 through 6: `ch1-coverage-by-year`, `ch2-psgc-mismatches`, `ch3a-cost-distribution`, `ch3b-abc-variance`, `ch4-schedule-variance`, `ch5a-regional-spend` (reactive to `region_picker`), `ch5b-local-hhi` (with `1,500` and `2,500` dashed `markLine` thresholds), `ch6a-rainfall-vs-spend` (8-hub scatter/bubble plot), and `ch6b-full-ledger-triage`.
3. **Regression tests (`tests/test_notebook_wasm_export.py`, `web/e2e/app.spec.ts`):**
   - Updated unit tests to assert default `--mode run --show-code`, explicit `show_code=False`, explicit `mode="edit"`, and `enable_wasm_edit_autorun()`.
   - Updated Playwright E2E to assert `--mode run --show-code`, all `9` interactive ECharts iframes mounting live `<canvas>` elements, two live Pyodide widgets (`region_picker` and `sim_psgc`), legacy redirect, and `0` WCAG 2.2 AA violations.

## Verification commands and observed outputs

- `uv run marimo check notebooks/01_flood_control_story.py`: PASSED (`0` warnings, `0` errors)
- `uv run ruff check .`: PASSED (`All checks passed!`)
- `uv run mypy src`: PASSED (`Success: no issues found in 12 source files`)
- `uv run infrapulse export-notebook`: PASSED (`mode: "run"`, `show_code: true`, `auto_instantiate_enabled: false`, `510` assets, `65393` embedded bytes, `CLAUDE.md` removed)
- `uv run pytest -v`: PASSED (`18 passed` in `4.85s`)
- `cd web && npm run build`: PASSED (`built in 1.83s`)
- `cd web && npx playwright test`: PASSED (`8 passed` in `9.1s` across `desktop-chrome` 1280x800 and `mobile-chrome` 390x844, `5.8s` to `6.4s` for live Pyodide `/notebook/` with 9 ECharts iframes and `0` WCAG 2.2 AA violations)
