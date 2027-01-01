# Hardcoded credentials, links, and paths audit (2027-01-01)

> Source: local audit of the tracked files and full Git history, and a test in a temporary Colima VM
> Collected: 2027-01-01
> Published: 2027-01-01

| Check | Result |
|---|---|
| Git history searched for Google, GitHub, AWS, Slack, Hugging Face, and `sk-` keys, and private keys | None found |
| `.env`, `.pem`, `tfvars`, and state files ever committed | None |
| PostgreSQL password and Superset secret key in `docker-compose.yml` | Published defaults. Replaced with random values in `.env` |
| `infrapulse.ph` in API error types | Not registered. Removed |
| `github.com/infrapulse-ph` in lineage events | Account does not exist. Replaced with the real repository |
| ECharts script from jsDelivr | Matches the npm package. Now pinned by hash |
| Home directory paths | Removed from living files. Raw receipts and archived specs keep them |

Password change on a database made with the old default: `make lakehouse-up` stopped, the new password failed, the runbook command ran, then the new password read the old row and the old password was refused.

A wrong ECharts hash stopped the script from loading. All 8 browser tests passed with the right one.
