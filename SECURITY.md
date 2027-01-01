# Security policy

Report a vulnerability privately through [GitHub security advisories](https://github.com/jpsam07/infrapulse-ph/security/advisories/new). Do not open a public issue. If that page is unavailable, open an issue that asks for a private contact and leave out the details.

Fixes go to the latest release only.

## What is exposed

- **Public site:** Static files on GitHub Pages. It has no server, accounts, or secrets.
- **API:** Not hosted publicly. If you host it, set `INFRAPULSE_API_KEY` and put it behind a proxy that adds HTTPS and rate limits. [ADR-0018](docs/adr/0018-api-key-for-protected-endpoints.md) lists the protected endpoints.
- **Docker Compose:** For local use. Ports bind to `127.0.0.1`, and `tool/init_env.sh` writes random passwords to `.env`, which Git ignores. SeaweedFS, MLflow, Dagster, Marquez, OPA, and Prometheus have no login, so do not open their ports to a network.
