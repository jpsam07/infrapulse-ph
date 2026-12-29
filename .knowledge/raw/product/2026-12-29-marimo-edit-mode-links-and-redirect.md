# Marimo WASM edit mode, single-source links, Vite dev routing, and legacy redirect verification receipt (v1.4.1)

- Captured: 2026-12-29
- Branch: `fix/marimo-notebook-links-and-live-ux`
- ADR: `docs/adr/0007-interactive-marimo-wasm-notebook-architecture.md` (Amendment 2026-12-29, v1.4.1)

## Root causes verified before edits

1. Cached pre-v1.4.0 browser tabs still linked to `/notebooks/flood-control-story.html` ("Read static Marimo notebook" and "Read full Marimo notebook"), which returned HTTP 404 after v1.4.0 removed the static dump.
2. `marimo export html-wasm --mode run --no-show-code` hid Marimo's cell editor and code controls, making the live WASM page look identical to a static HTML file.
3. In local `npm run dev`, Vite's SPA fallback intercepted `/notebook/` and returned the main React app `index.html` instead of `web/public/notebook/index.html`.
4. Switching to `marimo export html-wasm --mode edit` hit a Marimo default (`auto_instantiate: false` in `Exporter._prepare_display_config`), leaving cells unexecuted on load until `auto_instantiate` is flipped to `true`.

## Verified deliverables

1. **Marimo WASM edit mode with autorun (`src/infrapulse/notebook_export.py`, `notebooks/01_flood_control_story.py`):**
   - Set `DEFAULT_EXPORT_MODE = "edit"`, added `build_marimo_export_command()` (`--mode edit --no-sandbox`, without `--no-show-code`), and added `enable_wasm_edit_autorun()` to flip `auto_instantiate: false` to `auto_instantiate: true` inside the generated `web/public/notebook/index.html`.
   - Added a plain-English hero callout in `notebooks/01_flood_control_story.py` explaining that Python runs live in the browser in Marimo WASM edit mode.
2. **Single-source link config, Vite dev middleware, and legacy redirect (`web/src/config/links.ts`, `web/vite.config.ts`, `web/public/notebooks/flood-control-story.html`, `.github/workflows/deploy-pages.yml`):**
   - Created `web/src/config/links.ts` exporting `NOTEBOOK_URL` (default `./notebook/`, overridable via `VITE_NOTEBOOK_URL`), `LIVE_NOTEBOOK_URL` (`https://jpsam07.github.io/infrapulse-ph/notebook/`), and `ARCHITECTURE_DIAGRAM_URL`, wired into `StoryView.tsx`, `StartHereBanner.tsx`, and `App.tsx`.
   - Added Vite dev-server middleware in `web/vite.config.ts` redirecting `/notebook` to `/notebook/` (HTTP 302) and serving `web/public/notebook/index.html` directly during `npm run dev`.
   - Added a compact 20-line redirect page at `web/public/notebooks/flood-control-story.html` forwarding cached tabs and old bookmarks to `../notebook/`.
   - Added explicit `test -f web/dist/notebook/index.html` and `test -f web/dist/notebooks/flood-control-story.html` checks in `.github/workflows/deploy-pages.yml`.
3. **Clickable live links and doc sync:**
   - Added direct clickable links to `https://jpsam07.github.io/infrapulse-ph/` and `https://jpsam07.github.io/infrapulse-ph/notebook/` across `README.md` and `docs/`, and fixed stale ADR counts (`6 ADRs` -> `7 ADRs`) and `Python/DuckDB` notebook phrasing in `docs/EDA-STORY-CONTEXT.md`.

## Verification commands and observed outputs

- `uv run marimo check notebooks/01_flood_control_story.py`: PASSED (`0` warnings, `0` errors)
- `uv run infrapulse export-notebook`: PASSED (`mode: "edit"`, `auto_instantiate_enabled: true`, `510` assets, `65393` embedded bytes, `CLAUDE.md` removed)
- `uv run ruff check .`: PASSED (`All checks passed!`)
- `uv run mypy src`: PASSED (`Success: no issues found in 12 source files`)
- `uv run pytest -v`: PASSED (`18 passed` in `5.32s`, including edit-mode command and `auto_instantiate` unit tests)
- `cd web && npm run build`: PASSED (`built in 1.69s`, both `web/dist/notebook/index.html` and `web/dist/notebooks/flood-control-story.html` present)
- Local `npm run dev` probe: PASSED (`GET /notebook` -> `302` to `/notebook/`, `GET /notebook/` -> Marimo WASM title, `GET /notebooks/flood-control-story.html` -> `url=../notebook/`)
- `cd web && npx playwright test`: PASSED (`8 passed` in `8.6s` across `desktop-chrome` 1280x800 and `mobile-chrome` 390x844, verifying legacy redirect, edit-mode controls, live Pyodide reactivity on two widgets, and `0` WCAG 2.2 AA violations across all five app views)
