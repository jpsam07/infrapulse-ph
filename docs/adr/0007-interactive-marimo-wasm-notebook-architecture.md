# 0007: Adopt browser-executed Marimo html-wasm notebook backed by Gold JSON snapshots

`notebooks/01_flood_control_story.py` previously exported through `marimo export html` into a tracked static file (`web/public/notebooks/flood-control-story.html`). Because static HTML exports cannot run Python in the browser, interactive controls (the 5-contract tracer, region picker, and 4-trigger AI triage simulator) rendered as non-interactive widgets. The notebook also imported native `duckdb` and local `infrapulse` modules while reading gitignored `.duckdb` and raw CSV files, preventing browser execution under WebAssembly (WASM) and Pyodide. Meanwhile, `.github/workflows/deploy-pages.yml` omitted `marimo` and never rebuilt the notebook on deploy or weekly refresh.

We will refactor `notebooks/01_flood_control_story.py` to run on pure Python stdlib plus `marimo` only, reading the verified Gold JSON receipts (`eda.json`, `summary.json`, `eval.json`) across both local `marimo run` and browser Pyodide runtimes. To keep the region picker interactive without shipping the 3.3 MB `projects.json` catalog, `src/infrapulse/export.py` will add a compact `top_contracts_by_region` lookup (top 5 contracts per region, ~80 rows) to `summary.json`. A dedicated CLI command (`infrapulse export-notebook`) will validate those Gold JSON inputs, generate a self-contained staging notebook inside a gitignored build directory with embedded JSON payloads (~62 KB total) and a pure-Python offline triage helper verified against `src/infrapulse/triage.py`, run `marimo export html-wasm --mode run --no-show-code -f` into gitignored `web/public/notebook/`, remove stray generated `CLAUDE.md`, and verify `.nojekyll` and `index.html`.

## Considered options

- **Keep static `marimo export html` and accept read-only widgets:** Zero CI or refactor work, but breaks the interactive promise of the 5-contract tracer, region picker, and live 4-trigger AI triage simulator on GitHub Pages.
- **Fetch `./data/*.json` over HTTP inside Pyodide at runtime:** Avoids embedding JSON in a staging file, but adds subpath and CORS fragility under GitHub Pages (`/infrapulse-ph/notebook/`), fails when opened from alternate roots, and adds extra network fetches during Pyodide startup.
- **Pass `--execute` or `--mode edit` to `marimo export html-wasm`:** `--execute` embeds pre-rendered preview outputs while Pyodide boots, but requires spinning up an isolated WASM-pinned environment during every CI build; `--mode edit` exposes raw Python cells to public civic readers. `--mode run --no-show-code -f` gives a clean interactive app view with fast, deterministic CI builds.
- **Commit generated WASM assets under `web/public/notebook/`:** Avoids installing `marimo` during Pages deploys, but bloats git history with ~500 minified Marimo frontend files and lets notebook data drift from weekly Monday refreshes.

## Consequences

- `pyproject.toml` defines a dedicated `[dependency-groups].notebook` group containing `marimo>=0.13.0` (included by `dev`) so `.github/workflows/deploy-pages.yml` runs `uv sync --frozen --no-dev --group notebook` without pulling linters or test frameworks.
- `.github/workflows/ci.yml` runs `uv run marimo check notebooks/01_flood_control_story.py` and offline WASM staging tests on every pull request; `.github/workflows/deploy-pages.yml` rebuilds `web/public/notebook/` before `npm run build` and verifies both `web/dist/notebook/index.html` and `web/dist/notebooks/flood-control-story.html` exist before uploading the Pages artifact.
- All four in-app notebook links (`StoryView.tsx`, `StartHereBanner.tsx`, `App.tsx`) read one shared `NOTEBOOK_URL` constant in `web/src/config/links.ts` (defaulting to `./notebook/`, overridable via `VITE_NOTEBOOK_URL`), `web/vite.config.ts` serves `web/public/notebook/index.html` during `npm run dev` instead of falling back to the React SPA, and `web/e2e/app.spec.ts` verifies HTTP 200, zero 404 assets, zero page errors, legacy redirect behavior, and live Pyodide widget interaction on `/notebook/`.

## Amendment (2026-12-29, v1.4.1): Live edit mode with autorun, dev routing, and legacy redirect

After releasing v1.4.0, two real-world gaps surfaced: (1) cached pre-v1.4.0 browser tabs still linked to `/notebooks/flood-control-story.html` and hit `404`, and (2) `--mode run --no-show-code` hid Marimo's cell editor and code controls, making the live WASM page look identical to a static HTML export. Meanwhile, `npm run dev` fell back to the React app `index.html` on `/notebook/`.

We amended the export and web routing as follows:
- `src/infrapulse/notebook_export.py` now defaults to `marimo export html-wasm --mode edit --no-sandbox` and runs `enable_wasm_edit_autorun()` on the generated `index.html` to flip Marimo's default `auto_instantiate: false` to `true`, so readers immediately see every rendered chapter, chart, and interactive widget alongside live editable Python cells.
- `web/vite.config.ts` adds dev-server middleware redirecting `/notebook` to `/notebook/` and serving `web/public/notebook/index.html` directly during `npm run dev`.
- `web/public/notebooks/flood-control-story.html` ships a compact 20-line HTML redirect stub pointing to `../notebook/` so cached tabs and old bookmarks forward cleanly without restoring the retired 252 KB static HTML dump.
