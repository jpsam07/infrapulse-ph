/**
 * Single source of truth for external and static sub-app URLs.
 *
 * `NOTEBOOK_URL` defaults to `./notebook/` so GitHub Pages resolves it to
 * `https://jpsam07.github.io/infrapulse-ph/notebook/` while local `npm run dev`,
 * `npm run preview`, and Playwright E2E test the locally built WASM notebook.
 * Set `VITE_NOTEBOOK_URL` at build time if you need to override the target URL.
 */
export const DEFAULT_NOTEBOOK_URL = './notebook/';

export const LIVE_NOTEBOOK_URL = 'https://jpsam07.github.io/infrapulse-ph/notebook/';

const configuredNotebookUrl = (import.meta.env.VITE_NOTEBOOK_URL as string | undefined)?.trim();

export const NOTEBOOK_URL = configuredNotebookUrl || DEFAULT_NOTEBOOK_URL;

export const ARCHITECTURE_DIAGRAM_URL = './diagrams/end-to-end-dataflow.html';
