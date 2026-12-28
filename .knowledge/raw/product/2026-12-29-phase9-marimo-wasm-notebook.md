# Phase 9 interactive Marimo html-wasm notebook and ADR-0007 verification receipt

- Captured: 2026-12-29
- Branch: `fix/marimo-wasm-notebook`
- ADR: `docs/adr/0007-interactive-marimo-wasm-notebook-architecture.md`

## Verified deliverables

1. **Pure-Python Marimo notebook (`notebooks/01_flood_control_story.py`) and `summary.json` top-5 regional lookup (`src/infrapulse/export.py`):**
   - Removed native `duckdb`, `pydantic`, and `infrapulse.*` imports from `notebooks/01_flood_control_story.py`; PEP 723 metadata declares `marimo>=0.13.0` only.
   - Added `top_contracts_by_region` (top 5 contracts per region, ~80 rows) to `summary.json` in `src/infrapulse/export.py` so the region picker remains interactive without shipping the 3.3 MB `projects.json`.
   - Added embedded-JSON cell hooks (`embedded_eda_json`, `embedded_summary_json`, `embedded_eval_json`) with local Gold JSON fallback (`data/exports/web/` or `web/public/data/`) and a pure-Python stdlib offline triage helper verified for 100% parity with `src/infrapulse/triage.py`.
2. **Typed WASM notebook builder and CLI (`src/infrapulse/notebook_export.py`, `src/infrapulse/cli.py`, `.gitignore`):**
   - Added `uv run infrapulse export-notebook`, which validates `eda.json`, `summary.json`, and `eval.json`, stages a self-contained notebook into gitignored `data/exports/notebook_staging/`, runs `marimo -y export html-wasm --mode run --no-show-code --no-sandbox -o web/public/notebook -f` (with `stdin=subprocess.DEVNULL` and `timeout=120`), removes stray `CLAUDE.md`, guarantees `.nojekyll` and `index.html`, and guards against leaked `.duckdb`, `.csv`, `.parquet`, or `.env` files.
   - Added `web/public/notebook/` to `.gitignore` so 510 generated WASM asset files stay out of git.
   - Added 3 offline tests in `tests/test_notebook_wasm_export.py` covering fixture staging + `marimo check` + isolated execution, 8-case triage parity against `src/infrapulse/triage.py`, and `CLAUDE.md` cleanup + leak guards.
3. **Web routing, packaging, CI/Pages automation, and live Playwright verification:**
   - Removed tracked legacy `web/public/notebooks/flood-control-story.html` and updated all in-app links (`web/src/App.tsx`, `web/src/components/StartHereBanner.tsx`, `web/src/views/StoryView.tsx`) to `./notebook/`.
   - Added `[dependency-groups].notebook` (`marimo>=0.13.0`, included by `dev`) in `pyproject.toml`, wired `uv sync --frozen --no-dev --group notebook` and `uv run infrapulse export-notebook` into `.github/workflows/deploy-pages.yml`, and added `uv run marimo check notebooks/01_flood_control_story.py` to `.github/workflows/ci.yml`.
   - Expanded `web/e2e/app.spec.ts` to verify all links point to `./notebook/` and added a live `/notebook/` test on desktop and mobile verifying HTTP 200, zero 404s, zero page errors, Pyodide notebook rendering, and live 4-trigger triage reactivity when toggling the PSGC checkbox.

## Observed verification outputs

- `uv run infrapulse export-notebook`: PASSED (`asset_count=510`, `embedded_bytes=65,393`, `removed_files=["CLAUDE.md"]`, `.nojekyll` and `index.html` verified)
- `uv run marimo check notebooks/01_flood_control_story.py`: PASSED (`0` warnings, `0` errors)
- `uv run ruff check .`: PASSED (`All checks passed!`)
- `uv run mypy src`: PASSED (`Success: no issues found in 12 source files`)
- `uv run pytest -v`: PASSED (`16 passed`)
- `cd web && npm run build`: PASSED (`built in 1.76s`, `web/dist/notebook/index.html` present)
- `cd web && npx playwright test`: PASSED (`6 passed in 8.8s` across `desktop-chrome` 1280x800 and `mobile-chrome` 390x844, including live Pyodide `/notebook/` execution and `0` `@axe-core/playwright` WCAG 2.2 AA violations across all five app tabs)
